# Student Information System

A student information system modelled on the academic workflow of Copperbelt University. It exists in two versions:

- **Console/** — C++ console app with SQLite storage
- **Web/** — Django web app (in progress): role-based login, course registration, lecturer marks entry, and result release controls

**See the [web version](Web/README.md)**

## Local Setup & Installation for Web Version

Follow these steps to set up and run the project locally:

1. **Navigate to the project directory:**
   ```bash
   cd Web
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**
   * **On Windows:**
     ```bash
     venv\Scripts\activate
     ```
   * **On macOS/Linux:**
     ```bash
     source venv/bin/activate
     ```

4. **Install the required dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Apply database migrations:**
   ```bash
   python manage.py migrate
   ```

6. **Create an admin superuser account:**
   ```bash
   python manage.py createsuperuser
   ```

7. **Start the development server:**
   ```bash
   python manage.py runserver
   ```
   Once running, open your browser and go to `http://127.0.0.1:8000/`
