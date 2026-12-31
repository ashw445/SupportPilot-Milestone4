import unittest
from classifier import classify_complaint
from severity import analyze_severity
from agents import SupportPilot

class TelecomWorkflowTests(unittest.TestCase):
    def test_mobile_network_issue_is_classified(self):
        result=classify_complaint("My mobile has no signal and I cannot make calls")
        self.assertTrue(result["success"])
        self.assertEqual(result["category"],"Network Connectivity")

    def test_critical_outage_is_p1(self):
        result=analyze_severity("Complete outage, no service at all")
        self.assertEqual(result["priority"],"P1")

    def test_workflow_returns_five_agent_outputs(self):
        classification=classify_complaint("My fibre broadband is down and LOS light is red")
        result=SupportPilot().process_ticket("My fibre broadband is down and LOS light is red",classification)
        self.assertIn("diagnosis",result)
        self.assertIn("retrieval",result)
        self.assertIn("resolution",result)
        self.assertIn("validation",result)
        self.assertIn("escalation",result)
        self.assertGreater(len(result["resolution"]["steps"]),0)

if __name__=="__main__": unittest.main()
