from fastapi import APIRouter, Query
from typing import Optional
from app.services import datacrim_service

router = APIRouter(prefix="/datacrim", tags=["Datacrim"])


@router.get("/update-info")
def get_update_info():
    return datacrim_service.get_last_update_info()


@router.get("/crime-types")
def list_crime_types():
    return {"crime_types": datacrim_service.fetch_crime_types_info()}


@router.get("/years")
def list_years():
    return {"years": datacrim_service.get_available_years()}


@router.get("/departments")
def list_departments():
    return {"departments": datacrim_service.REAL_DEPARTMENTS}


@router.get("/provinces")
def list_provinces(
    department: Optional[str] = None,
    year: int = Query(2024, ge=2016, le=2024),
    crime_type: str = Query("robo_agravado"),
):
    return {"provinces": datacrim_service.fetch_provinces(department, year, crime_type)}


@router.get("/districts")
def list_districts(
    department: Optional[str] = None,
    province: Optional[str] = None,
    year: int = Query(2024, ge=2016, le=2024),
    crime_type: str = Query("robo_agravado"),
):
    return {"districts": datacrim_service.fetch_districts(department, province, year, crime_type)}


@router.get("/heatmap")
def get_heatmap(
    year: int = Query(2024, ge=2016, le=2024),
    crime_type: str = Query("robo_agravado"),
    department: Optional[str] = None,
    province: Optional[str] = None,
    district: Optional[str] = None,
    max_points: int = Query(1500, ge=100, le=5000),
):
    data = datacrim_service.fetch_crime_data(
        year=year,
        crime_type=crime_type,
        department=department,
        province=province,
        district=district,
        max_points=max_points,
    )
    return data


@router.get("/aggregated")
def get_aggregated(
    year: int = Query(2024, ge=2016, le=2024),
    crime_type: str = Query("robo_agravado"),
):
    data = datacrim_service.fetch_aggregated_by_dept(
        year=year,
        crime_type=crime_type,
    )
    return data


@router.get("/year-totals")
def get_year_totals(
    year: int = Query(2024, ge=2016, le=2024),
):
    return datacrim_service.fetch_year_totals(year)


@router.get("/multi-year-totals")
def get_multi_year_totals():
    return {"years": datacrim_service.fetch_multi_year_totals()}


@router.get("/layer-count")
def get_layer_count(
    year: int = Query(2024),
    crime_type: str = Query("robo_agravado"),
):
    crime_index = datacrim_service.CRIME_TYPE_INDEX.get(crime_type)
    if crime_index is None or year not in datacrim_service.YEAR_GROUP_START:
        return {"error": "Invalid params", "count": 0}
    layer_id = datacrim_service._get_layer_id(year, crime_index)
    count = datacrim_service._fetch_layer_count(layer_id)
    return {"layer_id": layer_id, "count": count}
