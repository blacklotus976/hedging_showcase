import os
import pandas as pd
from datetime import datetime
first_Time = True  # global flag
def printt(x: str):
    global first_Time
    if first_Time:
        print('==============EXTRA ECONOMIC DATA LOADER DEBUG LOGS==============')
        first_Time = False
    print(f'\t{x}')

class MacroDataLoader:
    def __init__(self, folder_path):
        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.colheader_justify', 'left')
        pd.set_option('display.precision', 7)
        pd.set_option('display.max_colwidth', None)

        self.folder = folder_path
        self.time_candidates = ['Date', 'date', 'observation_date', 'Observation_Date', 'OBSERVATION_DATE', 'timestamp',
                                'Timestamp', 'TIMESTAMP']
        self.dataframes = {}
        last_timestamps = []

        for file in os.listdir(self.folder):
            full_path = os.path.join(self.folder, file)
            try:
                df = self._load_file(full_path)
                df.columns = [col.strip() for col in df.columns]
                printt(df.columns)
                df = df.dropna(how='all')

                set_time = False
                for time_col in self.time_candidates:
                    if time_col in df.columns:
                        try:
                            df['observation_date'] = pd.to_datetime(df[time_col], errors='coerce')
                            set_time = True
                            break
                        except Exception:
                            continue

                if not set_time:
                    printt(f"No valid date column found in {file}. Skipping.")
                    continue

                df = df.dropna(subset=['observation_date'])
                df = df.sort_values('observation_date')
                self.dataframes[file] = df

                last_ts = df['observation_date'].max()
                last_timestamps.append(last_ts)
                printt(f'file {file} ends at {last_ts}')
                printt(f'CSV name: {file}, shape: {df.shape}, last timestamp: {last_ts}')
                printt(df.tail())
            except Exception as e:
                printt(f"Error loading {file}: {e}")

        if last_timestamps:
            global_last_timestamp = min([str(x) for x in last_timestamps])
            printt(f"\n🕒 Latest common timestamp across all datasets: {global_last_timestamp}")
        else:
            printt("\n⚠️ No valid datasets loaded. Cannot compute common timestamp.")

    def _load_file(self, full_path):
        try:
            with open(full_path, 'r') as f:
                first_line = f.readline()
            delimiter = ';' if ';' in first_line else ','

            df = pd.read_csv(full_path, delimiter=delimiter)
            return df
        except Exception as e:
            printt(f"Error reading file {full_path}: {e}")
            return pd.DataFrame()  # return empty DataFrame on failure

    def get_closest_macro_values(self, time_range):
        """
        time_range: list of two strings ['YYYY-MM-DD HH:MM:SS', 'YYYY-MM-DD HH:MM:SS']
        Returns: dict of {filename: {column: closest_value}}
        """
        start = pd.to_datetime(time_range[0])
        end = pd.to_datetime(time_range[1])
        midpoint = start + (end - start) / 2

        result = {}

        for name, df in self.dataframes.items():
            set_time = False
            for time_col in self.time_candidates:
                if time_col in df.columns:
                    try:
                        df['time_diff'] = (df[time_col] - midpoint).abs()
                        latest_time = df[time_col].max()
                        if midpoint > latest_time:
                            printt(
                                f"⚠️ Warning: midpoint {midpoint} is after the last date in {name} ({latest_time}). Using latest available data.")
                            closest_row = df.loc[df[time_col].idxmax()]
                        else:
                            closest_row = df.loc[df['time_diff'].idxmin()]
                        set_time = True
                        break
                    except Exception:
                        continue

            if not set_time:
                continue

            numeric_cols = df.select_dtypes(include='number').columns
            result[name] = {col: closest_row[col] for col in numeric_cols}

        return result


    def flatten_macro_snapshot(self, macro_snapshot):
        """
        Flattens nested macro snapshot dictionary into a flat list of numeric values.

        Args:
            macro_snapshot (dict): Output from get_closest_macro_values()

        Returns:
            List[float]: Flattened list of values suitable for np.array([...])
        """
        flat_values = []
        for file, values in macro_snapshot.items():
            for key, val in values.items():
                try:
                    flat_values.append(float(val))
                except (ValueError, TypeError):
                    # Skip non-numeric or malformed values
                    continue
        return flat_values

    def get_macro_features_flattened(self, time_range):
        return self.flatten_macro_snapshot(self.get_closest_macro_values(time_range))

# loader = MacroDataLoader('C:/Users/james/Downloads/ExtraEconomicData/')
# macro_snapshot = loader.get_macro_features_flattened(['2025-10-15 00:00:00', '2025-10-18 23:59:59'])
# printt(macro_snapshot)