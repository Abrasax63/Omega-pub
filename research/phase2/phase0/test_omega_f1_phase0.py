import unittest
from omega_f1_phase0 import (PROFILES,SPLITS,audit_split_definitions,assert_omega_immutable,
 assert_phi_bounded,assert_theta_unchanged,checkpoint_roundtrip,fingerprint,
 generate_episode,permute_placebo,rotate_first_pair,run_phase0_audit)

class Phase0Tests(unittest.TestCase):
 def test_disjoint_seed_and_profile_splits(self):
  a=audit_split_definitions(); self.assertTrue(a["seed_disjoint"]); self.assertTrue(a["profile_disjoint"])
 def test_generator_deterministic(self):
  a=generate_episode("source",1003); b=generate_episode("source",1003)
  self.assertEqual(fingerprint(a.features),fingerprint(b.features)); self.assertEqual(fingerprint(a.targets),fingerprint(b.targets))
 def test_transfer_profiles_held_out(self):
  s=set(SPLITS["source"][2]); d=set(SPLITS["development"][2]); t=set(SPLITS["transfer"][2])
  self.assertTrue(t.isdisjoint(s|d)); self.assertTrue(t.issubset(PROFILES))
 def test_model_input_exposes_only_current_covariates(self):
  ep=generate_episode("transfer",9000); current=ep.model_input(0)
  self.assertEqual(len(current),4); self.assertIsInstance(current,tuple)
  self.assertFalse(hasattr(current,"targets")); self.assertFalse(hasattr(current,"metadata"))
 def test_orthogonal_rotation_preserves_prediction(self):
  x=(0.2,-0.7,0.4,1.1); w=(-0.3,0.8,0.2,-0.5); xr,wr=rotate_first_pair(x,w)
  self.assertAlmostEqual(sum(a*b for a,b in zip(x,w)),sum(a*b for a,b in zip(xr,wr)),places=12)
 def test_seed_bounds_and_steps(self):
  with self.assertRaises(ValueError): generate_episode("source",9000)
  with self.assertRaises(ValueError): generate_episode("transfer",9000,steps=4)
 def test_state_guards(self):
  assert_theta_unchanged({"w":[1,2]},{"w":[1,2]}); assert_omega_immutable({"w":[0.1]},{"w":[0.1]})
  with self.assertRaises(AssertionError): assert_omega_immutable({"w":[0.1]},{"w":[0.2]})
  with self.assertRaises(AssertionError): assert_theta_unchanged({"w":[1]},{"w":[2]})
  before={"w":[1.0,2.0]}; snapshot=checkpoint_roundtrip(before); before["w"][0]=9.0
  with self.assertRaises(AssertionError): assert_theta_unchanged(snapshot,before)
 def test_phi_bounds(self):
  assert_phi_bounded([-1,0,1])
  with self.assertRaises(AssertionError): assert_phi_bounded([1.01])
  with self.assertRaises(AssertionError): assert_phi_bounded([float("nan")])
 def test_checkpoint_roundtrip(self):
  x={"theta":[0.1,0.2],"phi":[0.3],"omega":{"fixed":True}}; self.assertEqual(checkpoint_roundtrip(x),x)
 def test_placebo_preserves_marginals(self):
  x=[0.1,0.1,-0.5,2.0,3.0]; self.assertEqual(sorted(permute_placebo(x,41)),sorted(x))
 def test_phase0_audit_no_training(self):
  r=run_phase0_audit(); self.assertFalse(r["training_performed"]); self.assertEqual(r["status"],"PASS_PHASE0_FIXTURES")
  self.assertEqual(len(r["passed_checks"]),8); self.assertEqual(r["not_testable_yet"],["INT-06","INT-07","INT-09","INT-10"])

if __name__ == "__main__": unittest.main(verbosity=2)
