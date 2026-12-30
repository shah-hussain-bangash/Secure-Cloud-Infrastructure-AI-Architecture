"""Consecutive-sample policy, unknown handling and duplicate-notification boundaries."""
import unittest
from securecloud.readiness_alert import ReadinessAlert


class ReadinessAlertTests(unittest.TestCase):
    def test_policy_rejects_invalid_thresholds(self):
        for value in [0,11,True,1.5,'2']:
            with self.subTest(value=value),self.assertRaises(ValueError):ReadinessAlert(fire_after=value)
            with self.assertRaises(ValueError):ReadinessAlert(resolve_after=value)

    def test_initial_health_does_not_invent_recovery(self):
        alert=ReadinessAlert();self.assertEqual(alert.snapshot()['state'],'unknown')
        self.assertEqual(alert.observe('ready')['state'],'pending')
        result=alert.observe('ready')
        self.assertEqual(result['state'],'healthy');self.assertIsNone(result['transition'])
        self.assertEqual(result['opened'],0);self.assertEqual(result['resolved'],0)

    def test_repeated_failures_open_only_one_incident(self):
        alert=ReadinessAlert()
        self.assertEqual(alert.observe('not_ready')['state'],'pending')
        self.assertEqual(alert.observe('unreachable')['transition'],'opened')
        for _ in range(8):self.assertIsNone(alert.observe('not_ready')['transition'])
        self.assertEqual(alert.snapshot()['opened'],1);self.assertTrue(alert.snapshot()['alert_active'])

    def test_recovery_requires_consecutive_healthy_samples(self):
        alert=ReadinessAlert();alert.observe('not_ready');alert.observe('not_ready')
        first=alert.observe('ready');self.assertEqual(first['state'],'recovering');self.assertTrue(first['alert_active'])
        alert.observe('not_ready');self.assertEqual(alert.observe('ready')['state'],'recovering')
        resolved=alert.observe('ready');self.assertEqual(resolved['transition'],'resolved')
        self.assertFalse(resolved['alert_active']);self.assertEqual(resolved['resolved'],1)
        self.assertIsNone(alert.observe('ready')['transition'])

    def test_unknown_breaks_streaks_and_never_clears_active_incident(self):
        alert=ReadinessAlert();alert.observe('not_ready');alert.observe('unknown')
        self.assertEqual(alert.observe('not_ready')['state'],'pending')
        alert.observe('not_ready');alert.observe('ready')
        unknown=alert.observe('unknown');self.assertEqual(unknown['state'],'unknown')
        self.assertTrue(unknown['alert_active']);self.assertEqual(unknown['resolved'],0)
        self.assertEqual(alert.observe('ready')['state'],'recovering')
        self.assertEqual(alert.observe('ready')['transition'],'resolved')

    def test_invalid_observation_does_not_advance_state(self):
        alert=ReadinessAlert();before=alert.snapshot()
        for value in ['PRIVATE',None,{},[]]:
            with self.assertRaises(ValueError):alert.observe(value)
        self.assertEqual(alert.snapshot(),before)

    def test_new_observer_has_no_persisted_incident_or_delivery_claim(self):
        old=ReadinessAlert(fire_after=1);old.observe('unreachable')
        fresh=ReadinessAlert().snapshot();self.assertEqual(fresh['state'],'unknown')
        for key in ['alert_active','persistent','notifications_sent','production_ready']:self.assertFalse(fresh[key])

    def test_mutating_snapshot_does_not_change_state_and_second_incident_is_distinct(self):
        alert=ReadinessAlert(fire_after=1,resolve_after=1)
        first=alert.observe('not_ready');first['alert_active']=False
        self.assertTrue(alert.snapshot()['alert_active'])
        alert.observe('ready');second=alert.observe('unreachable')
        self.assertEqual(second['opened'],2);self.assertEqual(second['resolved'],1)
        self.assertEqual(second['transition'],'opened')


if __name__=='__main__':unittest.main()
