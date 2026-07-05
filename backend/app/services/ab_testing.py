from typing import Dict, Any, List, Optional
from loguru import logger
from enum import Enum
import random
import hashlib


class ABTestVariant(Enum):
    """A/B test variants."""
    CONTROL = "control"
    VARIANT_A = "variant_a"
    VARIANT_B = "variant_b"


class ABTestingFramework:
    """Framework for A/B testing recommendation strategies."""
    
    def __init__(self):
        self.active_tests = {}
        self.user_assignments = {}
    
    def create_test(
        self,
        test_id: str,
        name: str,
        description: str,
        variants: List[Dict[str, Any]],
        traffic_split: Optional[Dict[str, float]] = None
    ) -> bool:
        """
        Create a new A/B test.
        
        Args:
            test_id: Unique test ID
            name: Test name
            description: Test description
            variants: List of variant configurations
            traffic_split: Traffic split percentages (default: equal)
        
        Returns:
            Success status
        """
        try:
            if traffic_split is None:
                # Equal split
                split = 1.0 / len(variants)
                traffic_split = {variant["id"]: split for variant in variants}
            
            self.active_tests[test_id] = {
                "name": name,
                "description": description,
                "variants": variants,
                "traffic_split": traffic_split,
                "created_at": datetime.utcnow(),
                "status": "active"
            }
            
            logger.info(f"Created A/B test: {test_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating A/B test: {e}")
            return False
    
    def assign_user_to_variant(
        self,
        test_id: str,
        user_id: str
    ) -> Optional[str]:
        """
        Assign a user to a test variant.
        
        Args:
            test_id: Test ID
            user_id: User ID
        
        Returns:
            Assigned variant ID
        """
        try:
            if test_id not in self.active_tests:
                logger.warning(f"Test {test_id} not found")
                return None
            
            # Check if user already assigned
            assignment_key = f"{test_id}:{user_id}"
            if assignment_key in self.user_assignments:
                return self.user_assignments[assignment_key]
            
            # Consistent hashing for assignment
            hash_value = int(hashlib.md5(assignment_key.encode()).hexdigest(), 16)
            hash_normalized = hash_value / (2**32 - 1)
            
            # Determine variant based on traffic split
            test = self.active_tests[test_id]
            traffic_split = test["traffic_split"]
            
            cumulative = 0.0
            for variant_id, split in traffic_split.items():
                cumulative += split
                if hash_normalized <= cumulative:
                    self.user_assignments[assignment_key] = variant_id
                    logger.info(f"Assigned user {user_id} to variant {variant_id} in test {test_id}")
                    return variant_id
            
            # Fallback to first variant
            default_variant = list(traffic_split.keys())[0]
            self.user_assignments[assignment_key] = default_variant
            return default_variant
            
        except Exception as e:
            logger.error(f"Error assigning user to variant: {e}")
            return None
    
    def get_variant_config(
        self,
        test_id: str,
        variant_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get configuration for a variant.
        
        Args:
            test_id: Test ID
            variant_id: Variant ID
        
        Returns:
            Variant configuration
        """
        try:
            if test_id not in self.active_tests:
                return None
            
            test = self.active_tests[test_id]
            for variant in test["variants"]:
                if variant["id"] == variant_id:
                    return variant
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting variant config: {e}")
            return None
    
    def track_conversion(
        self,
        test_id: str,
        user_id: str,
        conversion_type: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Track a conversion event for a user in a test.
        
        Args:
            test_id: Test ID
            user_id: User ID
            conversion_type: Type of conversion (e.g., "playlist_created", "track_played")
            metadata: Additional metadata
        
        Returns:
            Success status
        """
        try:
            assignment_key = f"{test_id}:{user_id}"
            if assignment_key not in self.user_assignments:
                logger.warning(f"User {user_id} not assigned to test {test_id}")
                return False
            
            variant_id = self.user_assignments[assignment_key]
            
            # Store conversion (would go to database in production)
            conversion = {
                "test_id": test_id,
                "user_id": user_id,
                "variant_id": variant_id,
                "conversion_type": conversion_type,
                "timestamp": datetime.utcnow(),
                "metadata": metadata or {}
            }
            
            logger.info(f"Tracked conversion: {conversion}")
            return True
            
        except Exception as e:
            logger.error(f"Error tracking conversion: {e}")
            return False
    
    def calculate_test_results(
        self,
        test_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Calculate results for an A/B test.
        
        Args:
            test_id: Test ID
        
        Returns:
            Test results
        """
        try:
            if test_id not in self.active_tests:
                return None
            
            test = self.active_tests[test_id]
            variants = test["variants"]
            
            # Placeholder - would calculate from actual conversion data
            results = {
                "test_id": test_id,
                "name": test["name"],
                "variants": {},
                "winner": None,
                "statistical_significance": 0
            }
            
            for variant in variants:
                results["variants"][variant["id"]] = {
                    "users": 0,
                    "conversions": 0,
                    "conversion_rate": 0
                }
            
            logger.info(f"Calculated results for test {test_id}")
            return results
            
        except Exception as e:
            logger.error(f"Error calculating test results: {e}")
            return None
    
    def end_test(
        self,
        test_id: str,
        winner: Optional[str] = None
    ) -> bool:
        """
        End an A/B test.
        
        Args:
            test_id: Test ID
            winner: Winning variant ID (optional)
        
        Returns:
            Success status
        """
        try:
            if test_id not in self.active_tests:
                return False
            
            self.active_tests[test_id]["status"] = "ended"
            self.active_tests[test_id]["ended_at"] = datetime.utcnow()
            self.active_tests[test_id]["winner"] = winner
            
            logger.info(f"Ended test {test_id}, winner: {winner}")
            return True
            
        except Exception as e:
            logger.error(f"Error ending test: {e}")
            return False
    
    def get_user_test_context(
        self,
        user_id: str
    ) -> Dict[str, Any]:
        """
        Get all active test contexts for a user.
        
        Args:
            user_id: User ID
        
        Returns:
            Dictionary of test_id to variant_id
        """
        context = {}
        
        for test_id, test_data in self.active_tests.items():
            if test_data["status"] == "active":
                variant_id = self.assign_user_to_variant(test_id, user_id)
                if variant_id:
                    context[test_id] = {
                        "variant_id": variant_id,
                        "config": self.get_variant_config(test_id, variant_id)
                    }
        
        return context


# Global A/B testing framework instance
ab_testing_framework = ABTestingFramework()
