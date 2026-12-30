"""Single-container runner for multi-task F1 state-persistence mechanics."""
from __future__ import annotations
import math, selectors, shutil, subprocess, tempfile
from pathlib import Path
from typing import Sequence
from omega_f1_phase0 import Episode, EvaluatorSession
from omega_f1_sandbox import validate_pinned_image, IsolationProtocolError, _json_line, _read_message

def run_docker_sandboxed_sequence(
    episodes: Sequence[Episode], worker_path: str | Path, *, image: str,
    support_files: Sequence[str | Path], timeout: float = 10.0,
    memory_limit: str = "256m", cpu_limit: str = "1.0", pids_limit: int = 32,
) -> dict:
    """Run ordered episodes in ONE persistent worker; never reads future targets."""
    episodes=tuple(episodes)
    if len(episodes)<2:
        raise ValueError("at least two episodes are required to test cross-task persistence")
    validate_pinned_image(image)
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI unavailable; refusing unsandboxed fallback")
    if timeout<=0 or pids_limit<1:
        raise ValueError("invalid resource limits")
    worker=Path(worker_path).resolve(strict=True)
    supports=[Path(p).resolve(strict=True) for p in support_files]
    if not worker.is_file() or any(not p.is_file() or p.suffix!=".py" for p in supports):
        raise ValueError("worker and support files must be existing Python files")
    names=[p.name for p in supports]
    if len(names)!=len(set(names)) or worker.name in names:
        raise ValueError("support basenames must be unique")
    with tempfile.TemporaryDirectory(prefix="omega-f1-sequence-") as cwd:
        command=["docker","run","--rm","--pull=never","-i","--network=none","--read-only",
          "--memory",memory_limit,"--cpus",cpu_limit,"--pids-limit",str(pids_limit),
          "--cap-drop=ALL","--security-opt=no-new-privileges","--user=65534:65534",
          "--tmpfs","/tmp:rw,noexec,nosuid,size=16m",
          "--mount",f"type=bind,src={worker},dst=/worker.py,readonly"]
        for p in supports:
            command += ["--mount",f"type=bind,src={p},dst=/{p.name},readonly"]
        command += ["--entrypoint","python",image,"-I","-S","/worker.py"]
        process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            text=True,encoding="utf-8",bufsize=1,cwd=cwd,env={"PATH":"/usr/bin:/bin"})
        selector=selectors.DefaultSelector()
        selector.register(process.stdout,selectors.EVENT_READ)
        previous_phi=None
        total_updates=0
        task_results=[]
        try:
            for task_index,episode in enumerate(episodes):
                process.stdin.write(_json_line({"type":"task_start","task_index":task_index})); process.stdin.flush()
                try:
                    started=_read_message(process,selector,timeout)
                except IsolationProtocolError as exc:
                    detail=process.stderr.read() if process.poll() is not None else ""
                    raise IsolationProtocolError(f"{exc}; worker stderr: {detail[-4000:]}") from exc
                required={"type","task_index","theta","phi","momentum","step"}
                if set(started)!=required or started["type"]!="task_started" or started["task_index"]!=task_index:
                    raise IsolationProtocolError("invalid task-start acknowledgement")
                theta=tuple(float(x) for x in started["theta"])
                phi=tuple(float(x) for x in started["phi"])
                momentum=tuple(float(x) for x in started["momentum"])
                if len(theta)!=4 or len(momentum)!=4 or len(phi)!=3 or not all(math.isfinite(x) for x in theta+phi+momentum):
                    raise IsolationProtocolError("invalid state snapshot")
                if task_index and (theta!=(0.0,)*4 or momentum!=(0.0,)*4 or phi!=previous_phi):
                    raise IsolationProtocolError("task boundary did not reset theta/momentum while preserving phi")
                if task_index and started["step"]!=total_updates:
                    raise IsolationProtocolError("cumulative update counter was not preserved")
                session=EvaluatorSession(episode)
                predictions=[]
                for index in range(episode.steps):
                    observation=session.observation(index)
                    process.stdin.write(_json_line({"type":"observation","task_index":task_index,
                        "index":index,"covariates":list(observation.covariates)})); process.stdin.flush()
                    reply=_read_message(process,selector,timeout)
                    if set(reply)!={"type","task_index","index","prediction"} or reply["type"]!="prediction" or reply["task_index"]!=task_index or reply["index"]!=index:
                        raise IsolationProtocolError("invalid prediction message")
                    prediction=float(reply["prediction"])
                    if not math.isfinite(prediction): raise IsolationProtocolError("non-finite prediction")
                    session.submit_prediction(index,prediction)
                    target=session.reveal_after_prediction(index)
                    process.stdin.write(_json_line({"type":"feedback","task_index":task_index,
                        "index":index,"residual":float(target-prediction)})); process.stdin.flush()
                    ack=_read_message(process,selector,timeout)
                    if ack!={"type":"feedback_ack","task_index":task_index,"index":index}:
                        raise IsolationProtocolError("invalid feedback acknowledgement")
                    predictions.append(prediction)
                process.stdin.write(_json_line({"type":"task_end","task_index":task_index})); process.stdin.flush()
                ended=_read_message(process,selector,timeout)
                if set(ended)!={"type","task_index","theta","phi","momentum","step"} or ended["type"]!="task_ended" or ended["task_index"]!=task_index:
                    raise IsolationProtocolError("invalid task-end snapshot")
                ended_phi=tuple(float(x) for x in ended["phi"])
                if len(ended_phi)!=3 or not all(math.isfinite(x) for x in ended_phi) or ended["step"]!=total_updates+episode.steps:
                    raise IsolationProtocolError("invalid task-end state")
                process.stdin.write(_json_line({"type":"ablate_phi"})); process.stdin.flush()
                ablated=_read_message(process,selector,timeout)
                if set(ablated)!={"type","theta","phi","momentum","step"} or ablated["type"]!="phi_ablated":
                    raise IsolationProtocolError("invalid phi-ablation acknowledgement")
                if ablated["theta"]!=ended["theta"] or ablated["momentum"]!=ended["momentum"] or ablated["step"]!=ended["step"]:
                    raise IsolationProtocolError("phi ablation modified task state or update counter")
                process.stdin.write(_json_line({"type":"restore_phi"})); process.stdin.flush()
                restored=_read_message(process,selector,timeout)
                if set(restored)!={"type","theta","phi","momentum","step"} or restored["type"]!="phi_restored":
                    raise IsolationProtocolError("invalid phi-restoration acknowledgement")
                mismatches={key:{"before":ended[key],"after":restored[key]}
                            for key in ("theta","phi","momentum","step") if restored[key] != ended[key]}
                if mismatches:
                    raise IsolationProtocolError(
                        "phi restoration did not exactly restore the pre-ablation state; "
                        + _json_line({"mismatches":mismatches})
                    )
                total_updates+=episode.steps
                task_results.append({"task_index":task_index,"steps":episode.steps,"predictions":predictions,
                    "phi_at_start":list(phi),"phi_at_end":list(ended_phi),"step_at_start":started["step"],
                    "step_at_end":ended["step"],"phi_ablation_restoration_exact":True})
                previous_phi=ended_phi
            process.stdin.write(_json_line({"type":"stop"})); process.stdin.flush()
            done=_read_message(process,selector,timeout)
            if set(done)!={"type","tasks","observations","feedbacks","learner_updates","final_phi"} or done["type"]!="done":
                raise IsolationProtocolError("invalid completion message")
            expected=sum(e.steps for e in episodes)
            if done["tasks"]!=len(episodes) or done["observations"]!=expected or done["feedbacks"]!=expected or done["learner_updates"]!=expected:
                raise IsolationProtocolError("sequence totals do not match episodes")
            process.stdin.close()
            if process.wait(timeout=timeout)!=0: raise IsolationProtocolError("sequence worker exited unsuccessfully")
            return {"tasks":task_results,"total_updates":total_updates,"final_phi":done["final_phi"],
                "single_worker_process":True,"single_container":True,"training_performed":True}
        finally:
            selector.close()
            if process.poll() is None: process.kill(); process.wait()
            for pipe in (process.stdin,process.stdout,process.stderr):
                if pipe and not pipe.closed: pipe.close()
