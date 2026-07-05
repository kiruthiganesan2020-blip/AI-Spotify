from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.analytics_engine import analytics_engine
from app.services.ab_testing import ab_testing_framework

router = APIRouter()


@router.get("/discovery/{user_id}")
async def get_discovery_analytics(
    user_id: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get discovery analytics for a user.
    
    Args:
        user_id: User ID
        days: Number of days to analyze (default: 30)
        db: Database session
    
    Returns:
        Discovery analytics data
    """
    analytics = await analytics_engine.get_discovery_analytics(user_id, db, days)
    return analytics


@router.get("/behavior/{user_id}")
async def get_behavior_insights(
    user_id: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user behavior insights.
    
    Args:
        user_id: User ID
        days: Number of days to analyze (default: 30)
        db: Database session
    
    Returns:
        Behavior insights data
    """
    insights = await analytics_engine.get_user_behavior_insights(user_id, db, days)
    return insights


@router.get("/recommendation-effectiveness/{user_id}")
async def get_recommendation_effectiveness(
    user_id: str,
    days: int = 30,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get recommendation effectiveness metrics.
    
    Args:
        user_id: User ID
        days: Number of days to analyze (default: 30)
        db: Database session
    
    Returns:
        Recommendation effectiveness data
    """
    effectiveness = await analytics_engine.track_recommendation_effectiveness(user_id, db, days)
    return effectiveness


@router.get("/engagement/{user_id}")
async def predict_engagement(
    user_id: str,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Predict user engagement for the next period.
    
    Args:
        user_id: User ID
        db: Database session
    
    Returns:
        Engagement prediction
    """
    prediction = await analytics_engine.predict_user_engagement(user_id, db)
    return prediction


@router.get("/taste-evolution/{user_id}")
async def get_taste_evolution(
    user_id: str,
    days: int = 90,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Analyze evolution of user's music taste.
    
    Args:
        user_id: User ID
        days: Number of days to analyze (default: 90)
        db: Database session
    
    Returns:
        Music taste evolution data
    """
    evolution = await analytics_engine.get_music_taste_evolution(user_id, db, days)
    return evolution


@router.post("/ab-test/create")
async def create_ab_test(
    test_id: str,
    name: str,
    description: str,
    variants: list,
    traffic_split: Dict[str, float] = None
) -> Dict[str, Any]:
    """
    Create a new A/B test.
    
    Args:
        test_id: Unique test ID
        name: Test name
        description: Test description
        variants: List of variant configurations
        traffic_split: Traffic split percentages (optional)
    
    Returns:
        Creation status
    """
    success = ab_testing_framework.create_test(
        test_id,
        name,
        description,
        variants,
        traffic_split
    )
    
    return {"success": success, "test_id": test_id}


@router.get("/ab-test/assign/{test_id}/{user_id}")
async def assign_user_to_variant(
    test_id: str,
    user_id: str
) -> Dict[str, Any]:
    """
    Assign a user to a test variant.
    
    Args:
        test_id: Test ID
        user_id: User ID
    
    Returns:
        Assignment result
    """
    variant_id = ab_testing_framework.assign_user_to_variant(test_id, user_id)
    
    if variant_id is None:
        raise HTTPException(status_code=404, detail="Test not found")
    
    return {"test_id": test_id, "user_id": user_id, "variant_id": variant_id}


@router.post("/ab-test/conversion")
async def track_conversion(
    test_id: str,
    user_id: str,
    conversion_type: str,
    metadata: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Track a conversion event for a user in a test.
    
    Args:
        test_id: Test ID
        user_id: User ID
        conversion_type: Type of conversion
        metadata: Additional metadata (optional)
    
    Returns:
        Tracking status
    """
    success = ab_testing_framework.track_conversion(
        test_id,
        user_id,
        conversion_type,
        metadata
    )
    
    return {"success": success}


@router.get("/ab-test/results/{test_id}")
async def get_test_results(test_id: str) -> Dict[str, Any]:
    """
    Get results for an A/B test.
    
    Args:
        test_id: Test ID
    
    Returns:
        Test results
    """
    results = ab_testing_framework.calculate_test_results(test_id)
    
    if results is None:
        raise HTTPException(status_code=404, detail="Test not found")
    
    return results


@router.post("/ab-test/end/{test_id}")
async def end_ab_test(
    test_id: str,
    winner: str = None
) -> Dict[str, Any]:
    """
    End an A/B test.
    
    Args:
        test_id: Test ID
        winner: Winning variant ID (optional)
    
    Returns:
        End status
    """
    success = ab_testing_framework.end_test(test_id, winner)
    
    if not success:
        raise HTTPException(status_code=404, detail="Test not found")
    
    return {"success": success, "test_id": test_id, "winner": winner}


@router.get("/ab-test/context/{user_id}")
async def get_user_test_context(user_id: str) -> Dict[str, Any]:
    """
    Get all active test contexts for a user.
    
    Args:
        user_id: User ID
    
    Returns:
        User test context
    """
    context = ab_testing_framework.get_user_test_context(user_id)
    return context
