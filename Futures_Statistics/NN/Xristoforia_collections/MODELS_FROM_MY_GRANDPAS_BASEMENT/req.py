import os
import pkg_resources


def get_imports_from_file(file_path):
    imports = set()
    with open(file_path, 'r', encoding='utf-8') as file:  # Specify UTF-8 encoding
        for line in file:
            if line.startswith('import ') or line.startswith('from '):
                parts = line.split()
                if parts[0] == 'import':
                    imports.add(parts[1].split('.')[0])  # Get the top-level package
                elif parts[0] == 'from':
                    imports.add(parts[1])  # Get the package from the import statement
    return imports



def generate_requirements(folder_path):
    all_imports = set()
    for root, _, files in os.walk(folder_path):
        for file in files:
            if file.endswith('.py'):
                file_path = os.path.join(root, file)
                all_imports.update(get_imports_from_file(file_path))

    # Get installed packages and their versions
    installed_packages = {pkg.key: pkg.version for pkg in pkg_resources.working_set}

    # Create requirements.txt content
    requirements = []
    for package in all_imports:
        if package in installed_packages:
            requirements.append(f"{package}=={installed_packages[package]}")

    # Write to requirements.txt
    with open(os.path.join(folder_path, 'requirements.txt'), 'w') as req_file:
        req_file.write("\n".join(requirements))


# Specify the folder containing your Python scripts
folder_path = 'C:/Users/james/PycharmProjects/hedging/Futures_Statistics/NN/Xristoforia_collections/MODELS_FROM_MY_GRANDPAS_BASEMENT'
generate_requirements(folder_path)
