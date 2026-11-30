<!-- @format -->

# Energy Pipeline

Electricity consumption in Provence-Alpes-Côte d'Azur joined with Marseille weather.

## 1. Prerequisites

- Python 3.11 or newer
- Git

The project uses a standard Python virtual environment (`venv`) to isolate dependencies.

## 2. Clone the repository

```bash
git clone https://github.com/sarahmoussaoui/energy-pipeline.git
cd energy-pipeline
```

## 3. Create and activate a virtual environment

On Windows (PowerShell or CMD):

```powershell
py -3.12 -m venv venv
```

Activate it:

```powershell
venv\Scripts\activate
```

## 4. Install dependencies

Upgrade pip:

```bash
python -m pip install --upgrade pip
```

Install the project and its main dependencies:

```bash
python -m pip install .
```

Install development dependencies (pytest, ruff, and jupyterlab):

```bash
python -m pip install --group dev
```

## 5. Verify the installation

Check the Python version:

```bash
python --version
```

Check dependency consistency:

```bash
python -m pip check
```

## 6. Development tools

Run tests:

```bash
pytest
```

Check code quality:

```bash
ruff check .
```

Automatically fix linting issues:

```bash
ruff check . --fix
```

Format Python files:

```bash
ruff format .
```

Launch JupyterLab:

```bash
jupyter lab
```

## 7. Project structure

```text
energy-pipeline/
├── pyproject.toml
├── README.md
├── src/
│   └── energy_pipeline/
└── tests/
```

## 8. Environment management

To deactivate the virtual environment:

```bash
deactivate
```

To reactivate it later:

```powershell
venv\Scripts\activate
```
