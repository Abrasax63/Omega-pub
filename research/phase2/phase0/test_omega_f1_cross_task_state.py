"""Protocol tests for persistent cross-task F1 state; no benchmark transfer data."""
import json, subprocess, sys, unittest
from pathlib import Path
from omega_f1_trainable_learner import OnlineLinearF1Learner

PHASE0=Path(__file__).parent
WORKER=PHASE0/"omega_f1_sequence_worker.py"

class CrossTaskStateTests(unittest.TestCase):
    def test_python_learner_resets_only_task_local_state(self):
        learner=OnlineLinearF1Learner(feature_dim=4)
        for i in range(8):
            x=(0.2+i*0.01,0.3,-0.1,0.4)
            prediction=learner.predict(x)
            learner.reveal_feedback(0.7-prediction)
        old=learner.state
        learner.start_new_task()
        new=learner.state
        self.assertEqual(new.theta,(0.0,)*4)
        self.assertEqual(new.momentum,(0.0,)*4)
        self.assertEqual(new.phi,old.phi)
        self.assertEqual(new.step,old.step)

    def test_worker_keeps_one_learner_across_two_tasks(self):
        process=subprocess.Popen([sys.executable,str(WORKER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True,encoding="utf-8")
        def exchange(message):
            process.stdin.write(json.dumps(message)+"\n"); process.stdin.flush()
            return json.loads(process.stdout.readline())
        try:
            first=exchange({"type":"task_start","task_index":0})
            self.assertEqual(first["type"],"task_started")
            for i in range(3):
                p=exchange({"type":"observation","task_index":0,"index":i,"covariates":[0.2,0.3,0.4,0.1]})
                self.assertEqual(p["type"],"prediction")
                ack=exchange({"type":"feedback","task_index":0,"index":i,"residual":0.5-p["prediction"]})
                self.assertEqual(ack["type"],"feedback_ack")
            end=exchange({"type":"task_end","task_index":0})
            self.assertEqual(end["type"],"task_ended")
            second=exchange({"type":"task_start","task_index":1})
            self.assertEqual(second["theta"],[0.0]*4)
            self.assertEqual(second["momentum"],[0.0]*4)
            self.assertEqual(second["phi"],end["phi"])
            self.assertEqual(second["step"],end["step"])
            self.assertEqual(second["step"],3)
            done=exchange({"type":"stop"})
            self.assertEqual(done["learner_updates"],3)
            self.assertEqual(process.wait(timeout=5),0)
        finally:
            if process.poll() is None: process.kill(); process.wait()

if __name__=="__main__":
    unittest.main(verbosity=2)
