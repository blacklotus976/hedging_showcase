import time

import openrouteservice
import pandas as pd
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

from tqdm import tqdm

# Initialize the OpenRouteService client with your API key
client = openrouteservice.Client(key='5b3ce3597851110001cf6248b4ac96048bff468dafbcf904d5914b2d')

# Function to get coordinates
def get_coordinates(location_name):
    geocode = client.pelias_search(location_name)
    coordinates = geocode['features'][0]['geometry']['coordinates']
    print(f"Coordinates for {location_name}: {coordinates}")
    return coordinates

# Function to get travel time
def get_travel_time(origin, destination):
    coords = [origin, destination]
    routes = client.directions(coords, profile='driving-car', format='geojson')
    travel_time = routes['features'][0]['properties']['segments'][0]['duration'] / 60  # Convert seconds to minutes
    return travel_time

# Get coordinates for Dionysos and Athens
origin = get_coordinates("Dionysos, Greece")
destination = get_coordinates("Athens, Greece")

# Create a DataFrame to store the results
data = {'Date': [], 'Hour': [], 'Travel Time (minutes)': []}

# Loop through each hour of the last week
end_date = datetime.now()
start_date = end_date - timedelta(days=7)
current_date = start_date
fetched_for_rate_limit = 0
with tqdm(total=7 * 24, desc="Fetching Travel Times") as pbar:
    while current_date <= end_date:
        for hour in range(24):
            departure_time = current_date.replace(hour=hour, minute=0, second=0).isoformat()
            travel_time = get_travel_time(origin, destination)
            data['Date'].append(current_date.date())
            data['Hour'].append(hour)
            data['Travel Time (minutes)'].append(travel_time)
            fetched_for_rate_limit +=1
            if fetched_for_rate_limit==39:
                time.sleep(60)
                fetched_for_rate_limit = 0

            pbar.update(1)
        current_date += timedelta(days=1)


# Convert the data to a DataFrame
df = pd.DataFrame(data)
df.to_csv('travel_times.csv', index=False)

# Plot the data
plt.figure(figsize=(15, 10))
for date in df['Date'].unique():
    daily_data = df[df['Date'] == date]
    plt.plot(daily_data['Hour'], daily_data['Travel Time (minutes)'], label=str(date))

plt.xlabel('Hour of the Day')
plt.ylabel('Travel Time (minutes)')
plt.title('Travel Time from Dionysos to Athens per Hour')
plt.legend()
plt.grid(True)
plt.show()
