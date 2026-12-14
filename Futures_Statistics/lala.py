from tqdm import tqdm
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

# ----- Standard Variables -----
colors = ['blue', 'green', 'red', 'yellow', 'purple', 'orange']
depth_level =-1  # 0 for 2D, positive or negative for 3D effect
fractal_type = 'mandelbrot'  # Options: 'mandelbrot', 'burning_ship', 'sierpinski'
max_iter = 100
order = 4  # For Sierpinski

# New variables for shape painting
paint_shape = 'circle'  # 'circle' or 'square'
shape_size = 1 # size in pixels for the shape (width/height or diameter)

# ----- Fractal Functions -----
def mandelbrot(c, max_iter=100):
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = z*z + c
    return max_iter

def burning_ship(c, max_iter=100):
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = complex(abs(z.real), abs(z.imag))**2 + c
    return max_iter

def sierpinski_triangle(order):
    def midpoint(p1, p2):
        return (p1 + p2) / 2
    points = np.array([[0, 0], [1, 0], [0.5, np.sqrt(3)/2]])
    triangles = [points]
    for _ in range(order):
        new_triangles = []
        for tri in triangles:
            mid = [midpoint(tri[i], tri[(i+1)%3]) for i in range(3)]
            new_triangles += [
                np.array([tri[0], mid[0], mid[2]]),
                np.array([tri[1], mid[1], mid[0]]),
                np.array([tri[2], mid[2], mid[1]])
            ]
        triangles = new_triangles
    return triangles

# ----- Plotting Function with tqdm -----
import matplotlib.transforms as transforms

def plot_fractal(fractal_type='mandelbrot', depth=0, max_iter=100, order=4, paint_shape='circle', shape_size=3):
    fig, ax = plt.subplots(figsize=(8,8))
    ax.set_aspect('equal')
    ax.axis('off')

    if fractal_type in ['mandelbrot', 'burning_ship']:
        x_min, x_max, y_min, y_max = -2, 2, -2, 2
        width, height = 200, 200
        image = np.zeros((height, width))

        for x in range(width):
            for y in range(height):
                real = x_min + (x / width) * (x_max - x_min)
                imag = y_min + (y / height) * (y_max - y_min)
                c = complex(real, imag)
                if fractal_type == 'mandelbrot':
                    color_val = mandelbrot(c, max_iter)
                else:
                    color_val = burning_ship(c, max_iter)
                image[y, x] = color_val
        image = image / max_iter

        cmap = plt.get_cmap('plasma' if depth > 0 else 'viridis') if depth != 0 else plt.get_cmap('gray')

        # Parameters for shadow offset in points (1 point = 1/72 inch)
        dx, dy = 2/72., -2/72.
        offset = transforms.ScaledTranslation(dx, dy, fig.dpi_scale_trans)

        for x in range(width):
            for y in range(height):
                norm_val = image[y, x]
                if norm_val == 1.0:
                    continue
                color = cmap(norm_val)
                # Create a darker shadow color with alpha
                shadow_color = (0, 0, 0, 0.3)  # semi-transparent black shadow

                px = x_min + (x / width) * (x_max - x_min)
                py = y_min + (y / height) * (y_max - y_min)
                x_scale = (x_max - x_min) / width
                y_scale = (y_max - y_min) / height
                size_x = x_scale * shape_size
                size_y = y_scale * shape_size

                # Draw shadow shape with offset transform
                if paint_shape == 'circle':
                    shadow_circle = patches.Circle((px, py), radius=size_x/2, color=shadow_color, linewidth=0,
                                                   transform=ax.transData + offset, zorder=1)
                    ax.add_patch(shadow_circle)
                    main_circle = patches.Circle((px, py), radius=size_x/2, color=color, linewidth=0, zorder=2)
                    ax.add_patch(main_circle)
                elif paint_shape == 'square':
                    shadow_square = patches.Rectangle((px - size_x/2, py - size_y/2), size_x, size_y,
                                                      color=shadow_color, linewidth=0,
                                                      transform=ax.transData + offset, zorder=1)
                    ax.add_patch(shadow_square)
                    main_square = patches.Rectangle((px - size_x/2, py - size_y/2), size_x, size_y,
                                                    color=color, linewidth=0, zorder=2)
                    ax.add_patch(main_square)

    elif fractal_type == 'sierpinski':
        triangles = sierpinski_triangle(order)
        for i, tri in enumerate(triangles):
            color_idx = (i + depth) % len(colors)
            ax.fill(tri[:, 0], tri[:, 1], colors[color_idx])
    else:
        ax.text(0.5, 0.5, 'Fractal not implemented', ha='center', va='center')

    plt.show()


# ----- Usage Example -----
plot_fractal(fractal_type, depth_level, max_iter, order, paint_shape, shape_size)
