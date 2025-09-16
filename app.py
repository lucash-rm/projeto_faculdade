from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root@127.0.0.1/crud'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Tasks(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(100), unique=True, nullable=False)  
    date_created = db.Column(db.DateTime, default=datetime.utcnow)
    completed = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<Task {self.description}>'

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        task_description = request.form.get('description', '')
        if task_description.strip():
            new_task = Tasks(description=task_description.strip())
            try:
                db.session.add(new_task)
                db.session.commit()
                return redirect('/')
            except Exception as e:
                return f'Erro ao adicionar tarefa: {str(e)}'
    
    # Buscar tarefas
    tasks = Tasks.query.order_by(Tasks.date_created).all()
    return render_template('index.html', tasks=tasks) 

@app.route('/delete/<int:id>')
def delete_task(id):
    task_to_delete = Tasks.query.get_or_404(id)
    try:
        db.session.delete(task_to_delete)
        db.session.commit()
        return redirect('/')
    except Exception as e:
        return f'Erro ao deletar tarefa: {str(e)}'

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update_task(id):
    task = Tasks.query.get_or_404(id)
    
    if request.method == 'POST':
        new_description = request.form.get('description', '')
        if new_description.strip():
            task.description = new_description.strip()
            try:
                db.session.commit()
                return redirect('/')
            except Exception as e:
                return f'Erro ao atualizar tarefa: {str(e)}'
    
    return render_template('update.html', task=task)

@app.route('/complete/<int:id>')
def complete_task(id):
    task = Tasks.query.get_or_404(id)
    task.completed = not task.completed
    try:
        db.session.commit()
        return redirect('/')
    except Exception as e:
        return f'Erro ao atualizar tarefa: {str(e)}'

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5153)