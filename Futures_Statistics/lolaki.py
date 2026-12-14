import os
import json
import subprocess
import numpy as np
import matplotlib.pyplot as plt

# Define the project paths
project_path = "/home/noirfoqua976/Desktop/src/GeoComApp/bin"
output_path = "/home/noirfoqua976/Desktop/src/GeoComApp/bin/output.json"
# Define graph instances and parameters
#tuned for sa
graph_instances = [
    {
        "instance_uid": "simple_polygon_with_exterior_20_080",
        "num_points": 20,
        "points_x": [632, 1330, 3051, 5040, 5883, 8130, 9280, 9613, 9422, 8996, 8020, 8467, 6735, 4674, 2519, 973, 1205,
                     1929, 3203, 5345],
        "points_y": [1588, 1097, 470, 1077, 2766, 3629, 2836, 4963, 6363, 7327, 7611, 9720, 9183, 7865, 7692, 9797,
                     6005, 5812, 6301, 2923],
        "region_boundary": [0, 1, 2, 3, 6, 7, 8, 11, 15],
        "num_constraints": 11,
        "additional_constraints": [
            [3, 4], [5, 6], [9, 10], [10, 11], [11, 12], [12, 13], [13, 14], [14, 15], [15, 16], [18, 19], [19, 0]
        ],
    "method": "sa",
    },
    # Add other graph instances here as needed
]

parameters = {
    "alpha": [1, 2, 3, 4, 5],  # Define your range of alpha values
    "beta": [0.1, 0.5, 1.0, 2.0, 5.0],  # Define your range of beta values
}

results = []

# Iterate over each graph instance
for graph in graph_instances:
    graph_name = graph["instance_uid"]

    for alpha in parameters["alpha"]:
        for beta in parameters["beta"]:
            # Prepare input data
            input_data = graph.copy()
            input_data["parameters"] = {"alpha": alpha, "beta": beta}
            with open('input.json', 'w') as fp:
                json.dump(input_data, fp)

            # Run the C++ application
            command = [
                os.path.join(project_path, "main"),
                "-i", "input",  # Use stdin for input
                "-o", "output.json"  # Use stdout for output
            ]
            process = subprocess.run(
                command, input=json.dumps(input_data), text=True, capture_output=True, check=True
            )

            # Parse the output
            with open(output_path) as f:
                data = json.load(f)
                final_obtuse_count = data.get("obtuse_count", 0)
                initial_obtuse_count = graph.get("num_obtuse_triangles", 0)  # Add this key to your instances if needed

            # Store the result
            results.append({
                "method": "sa",
                "alpha": alpha,
                "beta": beta,
                "obtuse_before": initial_obtuse_count,
                "obtuse_after": final_obtuse_count
            })

# Prepare heatmap data
heatmap_data = np.zeros((len(parameters["beta"]), len(parameters["alpha"])))

for result in results:
    alpha = result["alpha"]
    beta = result["beta"]
    reduction = result["obtuse_before"] - result["obtuse_after"]

    alpha_idx = parameters["alpha"].index(alpha)
    beta_idx = parameters["beta"].index(beta)
    heatmap_data[beta_idx, alpha_idx] += reduction  # Aggregate reductions across graphs

# Create heatmap
plt.figure(figsize=(10, 8))
plt.imshow(heatmap_data, cmap="viridis", origin="lower", aspect="auto")
plt.colorbar(label="Reduction in Obtuse Triangles")
plt.xticks(ticks=np.arange(len(parameters["alpha"])), labels=parameters["alpha"])
plt.yticks(ticks=np.arange(len(parameters["beta"])), labels=parameters["beta"])
plt.xlabel("Alpha")
plt.ylabel("Beta")
plt.title("Heatmap of Reduction in Obtuse Triangles for Alpha and Beta Combinations")
plt.show()