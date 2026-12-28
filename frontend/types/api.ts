export interface HealthResponse {
  status: "healthy" | "degraded";
  services: {
    weather: boolean;
    yield: boolean;
    price: boolean;
  };
  errors: Record<string, string>;
}

export interface WeatherMetadata {
  region: string;
  min_target_date: string;
  latest_observed_date: string;
  max_target_date: string;
  supported_years: number[];
  operational_forecast_date: string;
  selected_algorithm: string;
  test_metrics: Record<
    string,
    {
      mae: number;
      rmse: number;
      r2: number;
      climatology_test_rmse: number;
      persistence_test_rmse: number;
    }
  >;
}

export interface YieldMetadata {
  districts: string[];
  crops: string[];
  seasons: string[];
  min_year: number;
  max_year: number;
  combinations: Record<string, Record<string, Record<string, number[]>>>;
  selected_algorithm: string;
  crop_specific_routed_count: number;
  test_metrics: {
    mae: number;
    rmse: number;
    r2: number;
    mape_pct: number;
    persistence_test_mae: number;
    persistence_test_rmse: number;
    persistence_test_r2: number;
  };
}

export interface PriceMetadata {
  commodities: string[];
  apmcs: string[];
  min_target_date: string;
  max_target_date: string;
  combinations: Record<string, Record<string, string[]>>;
  selected_algorithm: string;
  test_metrics: {
    mae: number;
    rmse: number;
    r2: number;
    mape_pct: number;
    persistence_test_mae: number;
    persistence_test_rmse: number;
    persistence_test_r2: number;
  };
}

export interface AppMetadata {
  architecture: string;
  region: string;
  weather: WeatherMetadata | null;
  yield: YieldMetadata | null;
  price: PriceMetadata | null;
}

export interface WeatherTargetPrediction {
  value: number;
  units: string;
  model: string;
  persistence_baseline: number;
  climatology_baseline: number;
  actual: number | null;
}

export interface WeatherHistoryPoint {
  date: string;
  rainfall_mm: number;
  max_temp_c: number;
  min_temp_c: number;
  oni: number;
}

export interface WeatherPredictResponse {
  region: string;
  target_year: number;
  target_month: number;
  forecast_target: string;
  forecast_mode: string;
  forecast_horizon_months: number;
  predictions: {
    rainfall_mm: WeatherTargetPrediction;
    max_temp_c: WeatherTargetPrediction;
    min_temp_c: WeatherTargetPrediction;
  };
  history_context: WeatherHistoryPoint[];
  test_metrics_summary: WeatherMetadata["test_metrics"];
  notes: string;
}

export interface YieldHistoryPoint {
  start_year: number;
  agricultural_year: string;
  actual_yield_t_per_ha: number;
}

export interface YieldPredictResponse {
  district: string;
  crop: string;
  season: string;
  target_year: number;
  agricultural_year: string;
  predicted_yield_t_per_ha: number;
  unit: string;
  model_name: string;
  hybrid_routing_used: string;
  persistence_baseline_t_per_ha: number | null;
  historical_mean_baseline_t_per_ha: number | null;
  actual_yield_t_per_ha: number | null;
  history_context: YieldHistoryPoint[];
  test_metrics_summary: YieldMetadata["test_metrics"];
  notes: string;
}

export interface PriceHistoryPoint {
  date: string;
  modal_price_rs_q: number;
}

export interface PricePredictResponse {
  apmc: string;
  commodity: string;
  target_year: number;
  target_month: number;
  forecast_target: string;
  origin_month: string;
  predicted_modal_price_rs_q: number;
  previous_modal_price_rs_q: number;
  predicted_price_change_rs_q: number;
  persistence_baseline_rs_q: number;
  actual_modal_price_rs_q: number | null;
  unit: string;
  model_name: string;
  history_context: PriceHistoryPoint[];
  test_metrics_summary: PriceMetadata["test_metrics"];
  notes: string;
}

export interface LiveDataStatus {
  open_meteo_source: string;
  open_meteo_note: string;
  latest_weather_month: string;
  noaa: {
    source: string;
    live_indices: string[];
    fallback_indices: string[];
    latest_valid_month: Record<string, string | null>;
  };
}

export interface IntegratedMetadata {
  commodities: string[];
  crop_mapping: Record<string, string>;
  apmc_district_map: Record<
    string,
    { price_district: string; yield_district: string }
  >;
  seasons: Record<string, string>;
  arrivals_scenarios: Record<string, string>;
  combinations: Record<string, Record<string, Record<string, number[]>>>;
  live_data_status: LiveDataStatus;
  recursive_price_horizon_months: number;
  empirical_6m_mae_by_step_rs_q: Record<string, number>;
}

export interface MonthlyPriceStep {
  horizon_step: number;
  target_month: string;
  predicted_modal_price_rs_q: number;
  step_price_change_rs_q: number;
  cumulative_change_from_origin_rs_q: number;
  persistence_baseline_rs_q: number;
  actual_modal_price_rs_q: number | null;
  scenario_arrivals_tonnes: number;
  weather_provenance: string;
}

export interface SingleOutlookResponse {
  mode: "cultivation" | "post_harvest";
  mode_title: string;
  commodity: string;
  yield_crop: string;
  apmc: string;
  district: string;
  yield_district: string;
  season: string;
  cycle_year: number;
  stage1_weather: {
    growing_season_months: Array<{
      date: string;
      rainfall_mm: number;
      max_temp_c: number;
      min_temp_c: number;
      oni: number;
      provenance: string;
    }>;
    seasonal_rain_mm: number;
    seasonal_tmax_c: number;
    seasonal_tmin_c: number;
  };
  stage2_yield: {
    yield_t_per_ha: number;
    unit: string;
    provenance: string;
    hybrid_routing_used: string;
    latest_historical_year_used: number;
  };
  stage3_price: {
    origin_month: string;
    forecast_start_month: string;
    forecast_end_month: string;
    origin_modal_price_rs_q: number;
    arrivals_scenario_label: string;
    unit: string;
    model_name: string;
    monthly_forecasts: MonthlyPriceStep[];
  };
  live_data_status: LiveDataStatus;
  assumptions: string[];
  uncertainty_note: string;
}

export interface ComparativeTimelinePoint {
  month: string;
  observed_price_rs_q: number | null;
  forecast_a_price_rs_q: number | null;
  forecast_b_price_rs_q: number | null;
}

export interface DualHorizonCompareResponse {
  forecast_a: SingleOutlookResponse;
  forecast_b: SingleOutlookResponse;
  comparative_timeline: ComparativeTimelinePoint[];
}
