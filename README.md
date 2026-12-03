# Student Information System

A student information system modelled on the academic workflow of Copperbelt University. It exists in two versions:

- **Console/** — C++ console app with SQLite storage
- **Web/** — Django web app (in progress): role-based login, course registration, lecturer marks entry, and result release controls

## Running the web version
cd Web
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
