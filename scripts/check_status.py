from app import app
from models import Catequisando

with app.app_context():
    status_list = [a.status for a in Catequisando.query.all()]
    print(set(status_list))
