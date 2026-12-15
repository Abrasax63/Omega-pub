import unittest
from omega_f1_phase0 import (PROFILES,SPLITS,EvaluatorSession,ModelObservation,audit_split_definitions,
 assert_omega_immutable,assert_phi_bounded,assert_theta_unchanged,checkpoint_roundtrip,
 fingerprint,generate_episode,permute_placebo,rotate_first_pair,run_phase0_audit)
class Phase0Tests(unittest.TestCase):
 def test_disjoint_seed_and_profile_splits(self):
  a=audit_split_definitions(); self.assertTrue(a['seed_disjoint']); self.assertTrue(a['profile_disjoint'])
 def test_generator_deterministic(self):
  a=generate_episode('source',1003); b=generate_episode('source',1003)
  self.assertEqual(fingerprint(a._features),fingerprint(b._features)); self.assertEqual(fingerprint(a._targets),fingerprint(b._targets))
 def test_transfer_profiles_held_out(self):
  s=set(SPLITS['source'][2]); d=set(SPLITS['development'][2]); t=set(SPLITS['transfer'][2])
  self.assertTrue(t.isdisjoint(s|d)); self.assertTrue(t.issubset(PROFILES))
 def test_model_observation_is_separate_payload(self):
  ep=generate_episode('transfer',9000); obs=ep.observation(0)
  self.assertIsInstance(obs,ModelObservation); self.assertEqual(len(obs.covariates),4)
  self.assertFalse(hasattr(obs,'targets')); self.assertFalse(hasattr(obs,'metadata')); self.assertFalse(hasattr(obs,'features'))
 def test_evaluator_requires_prediction_before_label(self):
  session=EvaluatorSession(generate_episode('source',1000))
  with self.assertRaises(RuntimeError): session.reveal_after_prediction(0)
  session.submit_prediction(0,0.0); target=session.reveal_after_prediction(0); self.assertIsInstance(target,float)
  with self.assertRaises(RuntimeError): session.reveal_after_prediction(0)
 def test_evaluator_enforces_matching_step(self):
  session=EvaluatorSession(generate_episode('source',1000)); session.submit_prediction(1,0.0)
  with self.assertRaises(RuntimeError): session.reveal_after_prediction(0)
 def test_orthogonal_rotation_is_function_preserving_control(self):
  x=(0.2,-0.7,0.4,1.1); w=(-0.3,0.8,0.2,-0.5); xr,wr=rotate_first_pair(x,w)
  self.assertAlmostEqual(sum(a*b for a,b in zip(x,w)),sum(a*b for a,b in zip(xr,wr)),places=12)
 def test_rotation_angle_is_episode_specific_and_not_profile_fixed(self):
  from omega_f1_phase0 import _sample_rotation_angle,_rng
  angles=[_sample_rotation_angle(_rng(seed,'covariates')) for seed in range(9000,9100)]
  self.assertTrue(all(-0.37 <= a <= 0.37 for a in angles))
  self.assertGreater(max(angles)-min(angles),0.5)
  # Profile labels alternate by seed; no class receives a fixed angle.
  a=angles[0::2]; b=angles[1::2]
  self.assertGreater(max(a)-min(a),0.5)
  self.assertGreater(max(b)-min(b),0.5)
 def test_gradual_drift_is_interpolated(self):
  from omega_f1_phase0 import _drift_weight
  a=(0.,0.,0.,0.); b=(1.,1.,1.,1.)
  self.assertEqual(_drift_weight(a,b,0,10,'gradual'),a)
  self.assertEqual(_drift_weight(a,b,9,10,'gradual'),b)
  self.assertAlmostEqual(_drift_weight(a,b,4,10,'gradual')[0],4/9)
 def test_rng_streams_are_independent_and_reproducible(self):
  from omega_f1_phase0 import _rng
  self.assertEqual(_rng(42,'weights').random(),_rng(42,'weights').random())
  self.assertNotEqual(_rng(42,'weights').random(),_rng(42,'covariates').random())
 def test_seed_bounds_and_steps(self):
  with self.assertRaises(ValueError): generate_episode('source',9000)
  with self.assertRaises(ValueError): generate_episode('transfer',9000,steps=4)
 def test_state_guards_and_deep_snapshot(self):
  assert_theta_unchanged({'w':[1,2]},{'w':[1,2]}); assert_omega_immutable({'w':[.1]},{'w':[.1]})
  with self.assertRaises(AssertionError): assert_omega_immutable({'w':[.1]},{'w':[.2]})
  with self.assertRaises(AssertionError): assert_theta_unchanged({'w':[1]},{'w':[2]})
  before={'w':[1.,2.]}; snap=checkpoint_roundtrip(before); before['w'][0]=9.
  with self.assertRaises(AssertionError): assert_theta_unchanged(snap,before)
 def test_phi_bounds(self):
  assert_phi_bounded([-1,0,1])
  with self.assertRaises(AssertionError): assert_phi_bounded([1.01])
  with self.assertRaises(AssertionError): assert_phi_bounded([float('nan')])
 def test_checkpoint_roundtrip(self):
  x={'theta':[.1,.2],'phi':[.3],'omega':{'fixed':True}}; self.assertEqual(checkpoint_roundtrip(x),x)
 def test_placebo_preserves_marginals(self):
  x=[.1,.1,-.5,2.,3.]; self.assertEqual(sorted(permute_placebo(x,41)),sorted(x))
 def test_phase0_audit_no_training(self):
  r=run_phase0_audit(); self.assertFalse(r['training_performed']); self.assertEqual(r['status'],'PASS_PHASE0_FIXTURES')
  self.assertIn('INT-13',r['passed_checks'])
if __name__=='__main__': unittest.main(verbosity=2)
