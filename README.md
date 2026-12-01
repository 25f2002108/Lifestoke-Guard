# LivestockGuard AI - Installation and Execution

## 1. Clone the Repository

git clone YOUR_REPOSITORY_URL

cd LivestockGuard_V2

## 2. Create Virtual Environment

python -m venv venv

## 3. Activate Virtual Environment

Windows:

venv\Scripts\activate

## 4. Install Dependencies

pip install -r requirements.txt

## 5. Configure Environment

Create a .env file and configure the required environment variables.

## 6. Initialize Database

flask --app app db upgrade

## 7. Run Application

python app.py

## 8. Open Application

http://127.0.0.1:5000
