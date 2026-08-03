"""Evaluation runner for AI agents using test datasets."""

import asyncio
import json
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.agents.jd_agent import JDUnderstandingAgent
from app.agents.resume_agent import ResumeParsingAgent
from app.agents.skills_agent import SkillsMatchAgent
from app.services.metrics_service import get_metrics_collector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EvalRunner:
    """Runs evaluation tests against AI agents."""
    
    def __init__(self):
        self.results = []
        self.metrics_collector = get_metrics_collector()
    
    async def run_jd_analysis_test(self, test_case: dict) -> dict:
        """Run JD analysis agent test."""
        agent = JDUnderstandingAgent()
        expected = test_case["expected"]
        
        try:
            result = await agent.analyze(test_case["input"]["job_description"])
            
            # Calculate score based on field matches
            role_match = 1 if result.role and expected.get("role") and expected["role"].lower() in result.role.lower() else 0
            skills_match = len(set(result.required_skills) & set(expected.get("required_skills", []))) / max(len(expected.get("required_skills", [])), 1)
            level_match = 1 if result.experience_level and expected.get("experience_level") and expected["experience_level"].lower() in result.experience_level.lower() else 0
            
            score = (role_match * 0.3 + skills_match * 0.5 + level_match * 0.2) * 100
            
            return {
                "test_id": test_case["test_id"],
                "agent": test_case["agent"],
                "passed": score >= 70,
                "score": round(score, 2),
                "details": {
                    "role_match": bool(role_match),
                    "skills_match_ratio": round(skills_match, 2),
                    "level_match": bool(level_match),
                },
                "result": {
                    "role": result.role,
                    "required_skills": result.required_skills,
                    "experience_level": result.experience_level,
                }
            }
        except Exception as e:
            return {
                "test_id": test_case["test_id"],
                "agent": test_case["agent"],
                "passed": False,
                "score": 0,
                "error": str(e),
            }
    
    async def run_skills_match_test(self, test_case: dict) -> dict:
        """Run skills match agent test."""
        agent = SkillsMatchAgent()
        expected = test_case["expected"]
        input_data = test_case["input"]
        
        try:
            result = await agent.match(
                candidate_skills=input_data["candidate_skills"],
                required_skills=input_data["required_skills"],
                optional_skills=input_data.get("optional_skills", []),
            )
            
            # Calculate score based on match percentage
            percentage_diff = abs(result.match_percentage - expected.get("match_percentage", 0))
            matched_diff = abs(len(result.matched_skills) - len(expected.get("matched_skills", [])))
            
            score = max(0, 100 - (percentage_diff * 2) - (matched_diff * 10))
            
            return {
                "test_id": test_case["test_id"],
                "agent": test_case["agent"],
                "passed": score >= 70,
                "score": round(score, 2),
                "details": {
                    "percentage_diff": percentage_diff,
                    "matched_count_diff": matched_diff,
                },
                "result": {
                    "match_percentage": result.match_percentage,
                    "matched_skills": result.matched_skills,
                    "missing_skills": result.missing_skills,
                }
            }
        except Exception as e:
            return {
                "test_id": test_case["test_id"],
                "agent": test_case["agent"],
                "passed": False,
                "score": 0,
                "error": str(e),
            }
    
    async def run_tests(self, dataset_path: str = "tests/test_eval_dataset.json") -> dict:
        """Run all evaluation tests."""
        dataset_file = Path(__file__).parent.parent / dataset_path
        
        if not dataset_file.exists():
            logger.error(f"Dataset file not found: {dataset_file}")
            return {"error": "Dataset file not found", "tests_run": 0, "passed": 0}
        
        with open(dataset_file) as f:
            test_cases = json.load(f)
        
        logger.info(f"Running {len(test_cases)} evaluation tests...")
        
        passed = 0
        failed = 0
        
        for test_case in test_cases:
            agent = test_case["agent"]
            
            if agent == "JDUnderstandingAgent":
                result = await self.run_jd_analysis_test(test_case)
            elif agent == "SkillsMatchAgent":
                result = await self.run_skills_match_test(test_case)
            elif agent == "ResumeParsingAgent":
                # Skip resume parsing tests as they need actual resume text
                logger.info(f"Skipping {test_case['test_id']} - requires resume file")
                continue
            else:
                logger.warning(f"Unknown agent: {agent}")
                continue
            
            self.results.append(result)
            
            if result["passed"]:
                passed += 1
                logger.info(f"✓ {test_case['test_id']}: PASSED (score: {result['score']})")
            else:
                failed += 1
                logger.error(f"✗ {test_case['test_id']}: FAILED (score: {result['score']})")
                if "error" in result:
                    logger.error(f"  Error: {result['error']}")
        
        metrics = self.metrics_collector.get_summary()
        
        return {
            "tests_run": len(self.results),
            "passed": passed,
            "failed": failed,
            "pass_rate": round(passed / max(len(self.results), 1) * 100, 2),
            "results": self.results,
            "metrics": metrics,
        }


async def main():
    """Main entry point for eval runner."""
    runner = EvalRunner()
    
    logger.info("=" * 60)
    logger.info("AI Hiring Intelligence - Evaluation Runner")
    logger.info("=" * 60)
    
    results = await runner.run_tests()
    
    logger.info("=" * 60)
    logger.info("RESULTS SUMMARY")
    logger.info("=" * 60)
    logger.info(f"Tests run: {results['tests_run']}")
    logger.info(f"Passed: {results['passed']}")
    logger.info(f"Failed: {results['failed']}")
    logger.info(f"Pass rate: {results['pass_rate']}%")
    
    if "metrics" in results:
        m = results["metrics"]["overall"]
        logger.info("")
        logger.info("LLM METRICS")
        logger.info("-" * 40)
        logger.info(f"Total calls: {m['total_calls']}")
        logger.info(f"Total tokens: {m['total_tokens']}")
        logger.info(f"Total cost: ${m['total_cost_usd']:.6f}")
        logger.info(f"Avg latency: {m['avg_latency_ms']:.0f}ms")
        logger.info(f"Success rate: {m['success_rate']}%")
    
    # Exit with error code if any tests failed
    if results["failed"] > 0:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())