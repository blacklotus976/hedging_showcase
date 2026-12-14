from zipfile import ZipFile

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse
import os
from typing import List
import pandas as pd
import logging
from Futures_Statistics.Tests.BackTesting.ANH_stuff.ANH_BackTestingService import ANH_backTest
from Futures_Statistics.Clients import MySQL_DB_FUNCTIONS_COLLECTION as mdfc
from Futures_Statistics.Services import UiUiTheAnalyser as uiui

app = FastAPI()

class AlgorithmParams(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")
    targets: List[float] = Field(..., description="List of 5 target values")
    takeouts: List[int] = Field(..., description="List of 5 takeout values")

class ONOH5_PARAMS(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")
    targets: List[float] = Field(..., description="List of 5 target values")
    oh_targets: List[float] = Field(..., description="List of 2 target values")
    oh_takeouts: List[int] = Field(..., description="List of 2 takeout values")
    tvp: float = Field(..., description="TVP value")

class NOOH_FIB_TUNED_PARAMS(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")
    takeouts: List[int] = Field(..., description="List of 5 takeout values")
    target_adjustment_factor: int = Field(..., description="Target adjustment factor value")
    show_analytical_logs: bool = Field(..., description="Show analytical logs value")

class nooh5_auto_adjusted_params(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")
    takeouts: List[int] = Field(..., description="List of 5 takeout values")
    delay: int = Field(..., description="Delay value")
    minutes_to_look_back: int = Field(..., description="Minutes to look back value")
    target_adjustment_factor: int = Field(..., description="Target adjustment factor value")
    use_volatility_adjsutment: bool = Field(..., description="Use volatility adjustment value")
    use_volume_entry: bool = Field(..., description="Use volume entry value")
    volume_above: float = Field(..., description="Volume above value")
    use_extreme_probability_refinement: bool = Field(..., description="Use extreme probability refinement value")
    use_bb_bands: bool = Field(..., description="Use BB bands value")
    bbbands_std_dev: int = Field(..., description="BB bands standard deviation value")

class statistics_params(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")
    mode: str = Field(..., description="Mode value, month/week/day")
    n: int = Field(..., description="N value")

class DataRequestParams(BaseModel):
    start_date: str = Field(..., description="Start date in the format YYYY-MM-DD HH:MM:SS")
    end_date: str = Field(..., description="End date in the format YYYY-MM-DD HH:MM:SS")
    coin: str = Field(..., description="Coin format should be BASE/QUOTE")

ANH = ANH_backTest(fees=0)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Algorithm API"}

@app.post("/test_ONOH5/")
def test_onoh5(params: ONOH5_PARAMS):
    if len(params.targets) != 5 or len(params.oh_targets) != 2 or len(params.oh_takeouts) != 2:
        raise HTTPException(status_code=400, detail="The length of 'targets', 'oh_targets', and 'oh_takeouts' must be 5, 2, and 2 respectively")

    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")

        # Run the algorithm with the provided parameters
        TARGETS = tuple(params.targets)
        OH_TARGETS = tuple(params.oh_targets)
        OH_TAKEOUTS = tuple(params.oh_takeouts)
        tvp = float(params.tvp)
        gross, total_cases, analytics = ANH.ENH_EEA_static_5_OHONLY_BACKEND_VERSIONA(
            df=df.copy(), targets=TARGETS, oh_level=OH_TARGETS, oh_takeouts=OH_TAKEOUTS, tvp=tvp, leverage=1, print_statements=False)

        result = {
            "gross": gross,
            "total_cases": total_cases,
            "analytics": analytics
        }
        return result
    except Exception as e:
        logging.error(f"Error running algorithm: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test_nooh5_auto_adjusted/")
def test_nooh5_auto_adjusted(params: nooh5_auto_adjusted_params):
    if len(params.takeouts) != 5 or params.target_adjsutment_factor > len(params.takeouts)-1:
        raise HTTPException(status_code=400, detail="The length of 'takeouts' must be 5 and 'target_adjsutment_factor' must be less than the length of 'takeouts'")

    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")

        takeouts = params.takeouts
        delay = params.delay
        look_back = params.minutes_to_look_back
        target_adjustment_factor = params.target_adjustment_factor
        use_volatility_adjsutment = params.use_volatility_adjsutment
        use_volume_entry = params.use_volume_entry
        volume_above = params.volume_above
        use_extreme_probability_refinement = params.use_extreme_probability_refinement
        use_bb_bands = params.use_bb_bands
        bbbands_std_dev = params.bbbands_std_dev
        gross, cases_counter, major_statistics, trades_to_return= ANH.NOOH_auto_adjusted_BACKEND_VERSIONA(df, takeouts, leverage=1, delay=delay, look_back=look_back,
                                            target_adjustment_factor=target_adjustment_factor, use_volatility_adjsutment=use_volatility_adjsutment,
                                            use_volume_entry=use_volume_entry, volume_above=volume_above,
                                            use_extreme_probability_refinement=use_extreme_probability_refinement, use_bb_bands=use_bb_bands,
                                            bbbands_std_dev=bbbands_std_dev)

        result = {
            "gross": gross,
            "total_cases": cases_counter,
            "major_statistics": major_statistics,
            "analytics": trades_to_return
        }
        return result
    except Exception as e:
        logging.error(f"Error running algorithm: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test_nooh_fib/")
def test_nooh_fib(params: NOOH_FIB_TUNED_PARAMS):
    if len(params.takeouts) != 5:
        raise HTTPException(status_code=400, detail="The length of 'takeouts' must be 5 and 'target_adjsutment_factor' must be less than the length of 'takeouts'")

    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")

        takeouts = params.takeouts
        target_adjustment_factor = params.target_adjustment_factor
        show_analytical_logs = params.show_analytical_logs


        profits, cases_counter, statistics, trades_to_return = ANH.NOOH_FIB_BACKEND_VERSIONA(df, takeouts, target_adjustment_factor, show_analytics=show_analytical_logs)

        result = {
            "special mssg from devs": f"show_analytical_logs is set to {show_analytical_logs}, in extra logs you can see more info on each trade",
            "gross": profits,
            "total_cases": cases_counter,
            "major_statistics": statistics,
            "general avg pnl per trade": profits/cases_counter if cases_counter != 0 else 0,
            "analytics": trades_to_return
        }
        return result
    except Exception as e:
        logging.error(f"Error running algorithm: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test_enh_eea_static_5_INNER_ONLY/")
def test_enh_eea_static_5_INNER_ONLY(params: AlgorithmParams):
    if len(params.targets) != 5 or len(params.takeouts) != 5:
        raise HTTPException(status_code=400, detail="The length of 'targets' and 'takeouts' must be 5")

    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")

        # Run the algorithm with the provided parameters
        TARGETS = tuple(params.targets)
        TAKEOUTS = tuple(params.takeouts)
        gross, total_cases, analytics = ANH.ENH_EEA_static_5_NOOH_BACKEND_VERSION(
            df=df.copy(), targets=TARGETS, takeouts=TAKEOUTS, leverage=1, print_statements=False)

        result = {
            "gross": gross,
            "total_cases": total_cases,
            "analytics": analytics
        }
        return result
    except Exception as e:
        logging.error(f"Error running algorithm: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/statistics/get_statistics")
def get_statistics(params: statistics_params):
    if params.mode not in ['month', 'week', 'day']:
        raise HTTPException(status_code=400, detail="The 'mode' parameter must be one of 'month', 'week', or 'day'")
    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")

        # Calculate statistics
        mode = params.mode
        n = params.n
        start_date = params.start_date.replace(" ", "T") + 'Z'
        end_date = params.end_date.replace(" ", "T") + 'Z'
        ranges = uiui.generate_time_interval_ranges_tz_to_db(start=start_date, end=end_date, mode=mode, number=n)
        statistics_list = []
        for range in ranges:
            start_db_date = range[0]
            end_db_date = range[1]
            ohlcv_data = mdfc.get_ohlcv_data(params.coin, start_db_date, end_db_date)
            df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            statistics = uiui.calculate_indicators(df.copy())
            statistics_list.append(statistics)

        statistics_df = pd.DataFrame(statistics_list)
        general_ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        general_ohlcv_df = pd.DataFrame(general_ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        # Save DataFrames to CSV files
        statistics_csv = "statistics.csv"
        general_ohlcv_csv = "general_ohlcv.csv"
        statistics_df.to_csv(statistics_csv, index=False)
        general_ohlcv_df.to_csv(general_ohlcv_csv, index=False)

        # Create a zip file containing both CSV files
        zip_filename = "data.zip"
        with ZipFile(zip_filename, 'w') as zipf:
            zipf.write(statistics_csv)
            zipf.write(general_ohlcv_csv)

        # Remove the individual CSV files after zipping
        os.remove(statistics_csv)
        os.remove(general_ohlcv_csv)

        return FileResponse(zip_filename, media_type='application/zip', filename=zip_filename)
    except Exception as e:
        logging.error(f"Error calculating statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/get_data_as_csv/")
def get_data_as_csv(params: DataRequestParams):
    try:
        # Fetch data from the database
        ohlcv_data = mdfc.get_ohlcv_data(params.coin, params.start_date, params.end_date)
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        if df.empty:
            raise HTTPException(status_code=404, detail="Data not available for the given date range and coin")
        # Save DataFrame to CSV file
        csv_filename = "data.csv"
        df.to_csv(csv_filename, index=False)

        return FileResponse(csv_filename, media_type='text/csv', filename=csv_filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)