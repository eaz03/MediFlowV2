# MediFlow  

MediFlow is a web-based application designed to streamline the analysis of Optical Coherence Tomography (OCT) exams for ophthalmologists. This guide will walk you through the steps to **download, install, and run the project** on your local machine.

---

## **Prerequisites**  

Before setting up MediFlow, ensure that the following are installed:  
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** (Python package and project manager; it installs the right Python version for you)  
- **Git**  

Additionally, the project requires **Tesseract OCR** to be installed. Follow the instructions below to install it from the [UB Mannheim Tesseract Repository](https://github.com/UB-Mannheim/tesseract/wiki).

---

## **Installation Instructions**

### 1. Clone the Repository  
First, clone the MediFlow project repository to your local machine. Open a terminal and run:  

```bash
git clone <your-repository-url>
cd <your-repository-folder>
```

### 2. Install Dependencies  
Dependencies are declared in `pyproject.toml` and pinned in `uv.lock`. Create the virtual environment (`.venv`) and install everything with:

```bash
uv sync
```

To add or remove a package, use `uv add <package>` / `uv remove <package>` (this updates `pyproject.toml` and `uv.lock`).

---

### 3. Install Tesseract OCR  
You need to install **Tesseract OCR** to enable the OCR functionality. Follow the steps below:  

1. Visit the [UB Mannheim Tesseract Repository](https://github.com/UB-Mannheim/tesseract/wiki).  
2. Download and install the **Tesseract executable** for your operating system.  
3. Add Tesseract to your system’s PATH (check the installation guide for instructions).  
4. Verify the installation by running:

```bash
tesseract --version
```

---

### 4. Set up the Django Project  
1. **Run migrations** to set up the database schema:

```bash
uv run python manage.py migrate
```

2. **Create a superuser** to access the admin panel:

```bash
uv run python manage.py createsuperuser
```

---

### 5. Run the Development Server  
Start the Django development server:

```bash
uv run python manage.py runserver
```

The application will be available at:  
[http://127.0.0.1:8000](http://127.0.0.1:8000)

---

### 6. Accessing the Admin Panel  
You can log in to the **admin panel** using the superuser credentials you created earlier:  
[http://127.0.0.1:8000/admin](http://127.0.0.1:8000/admin)

---

### 7. Settings and environment variables
Settings live in `mediflow/settings/`:
- `base.py`: shared by every environment.
- `dev.py`: the default for local development. It works with no configuration.
- `prod.py`: for a server. Select it with `DJANGO_SETTINGS_MODULE=mediflow.settings.prod`.

| Variable | Used by | Meaning |
|---|---|---|
| `DJANGO_SECRET_KEY` | prod (required), dev (optional) | Long random secret, unique per server |
| `DJANGO_ALLOWED_HOSTS` | prod (required), dev (optional) | Comma-separated host names or IPs |
| `DJANGO_DEBUG` | dev | `false` to turn off debug pages locally |
| `DJANGO_SECURE_COOKIES` | prod | `false` only for a server without HTTPS |

To generate a secret key:
```bash
uv run python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Logs are written to the console and to `logs/mediflow.log`. That folder is git-ignored because logs can contain patient identifiers.

---

## **Usage**  
- Upload OCT exam files from the web interface.  
- Use the OCR functionality to extract data automatically.  
- Manage patients, exams, and results through the admin panel.

---

## **Troubleshooting**  
- If you encounter issues with **Tesseract**, ensure it is properly installed and available in your system's PATH.
- For dependency-related errors, try reinstalling the packages using:  
  ```bash
  uv sync --reinstall
  ```

---
