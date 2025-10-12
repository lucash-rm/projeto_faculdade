from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone, timedelta

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root@127.0.0.1/crud'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'sua_chave_secreta_aqui'
db = SQLAlchemy(app)

# Fuso horário de Brasília (UTC-3)
def get_brasilia_time():
    """Retorna a data/hora atual no fuso de Brasília"""
    # Obtém o UTC atual com timezone
    utc_now = datetime.now(timezone.utc)
    # Converte para Brasília (UTC-3)
    brasilia_offset = timedelta(hours=-3)
    brasilia_time = utc_now.astimezone(timezone(brasilia_offset))
    return brasilia_time

class Tasks(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(100), unique=True, nullable=False)  
    date_created = db.Column(db.DateTime, default=lambda: get_brasilia_time())
    completed = db.Column(db.Boolean, default=False)

    def __repr__(self):
        return f'<Task {self.description}>'

    def get_formatted_date(self):
        """Retorna a data formatada no padrão brasileiro"""
        if self.date_created:
            # Se a data não tem timezone, assume que é local e formata diretamente
            if self.date_created.tzinfo is None:
                return self.date_created.strftime('%d/%m/%Y às %H:%M')
            else:
                # Se tem timezone, converte para Brasília
                brasilia_offset = timedelta(hours=-3)
                brasilia_time = self.date_created.astimezone(timezone(brasilia_offset))
                return brasilia_time.strftime('%d/%m/%Y às %H:%M')
        return "Data não disponível"

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        task_description = request.form.get('description', '').strip()
        if task_description:
           
            existing_task = Tasks.query.filter_by(description=task_description).first()
            if existing_task:
                flash('❌ Esta tarefa já existe!', 'error')
                return redirect('/')
            
            new_task = Tasks(description=task_description)
            try:
                db.session.add(new_task)
                db.session.commit()
                flash('✅ Tarefa adicionada com sucesso!', 'success')
                return redirect('/')
            except Exception as e:
                flash(f'❌ Erro ao adicionar tarefa: {str(e)}', 'error')
                return redirect('/')
        else:
            flash('⚠️ Por favor, digite uma tarefa válida!', 'warning')
            return redirect('/')
    
    # Buscar tarefas
    tasks = Tasks.query.order_by(Tasks.date_created.desc()).all()
    return render_template('index.html', tasks=tasks) 

@app.route('/delete/<int:id>')
def delete_task(id):
    task_to_delete = Tasks.query.get_or_404(id)
    task_description = task_to_delete.description
    try:
        db.session.delete(task_to_delete)
        db.session.commit()
        flash(f'🗑️ Tarefa "{task_description}" excluída com sucesso!', 'success')
        return redirect('/')
    except Exception as e:
        flash(f'❌ Erro ao excluir tarefa: {str(e)}', 'error')
        return redirect('/')

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update_task(id):
    task = Tasks.query.get_or_404(id)
    original_description = task.description
    
    if request.method == 'POST':
        new_description = request.form.get('description', '').strip()
        if new_description:
            # Verificar se a nova descrição já existe (excluindo a tarefa atual)
            existing_task = Tasks.query.filter(
                Tasks.description == new_description, 
                Tasks.id != id
            ).first()
            
            if existing_task:
                flash('❌ Já existe outra tarefa com esta descrição!', 'error')
                return render_template('update.html', task=task)
            
            task.description = new_description
            try:
                db.session.commit()
                if original_description != new_description:
                    flash('✏️ Tarefa atualizada com sucesso!', 'success')
                else:
                    flash('ℹ️ Nenhuma alteração foi feita.', 'info')
                return redirect('/')
            except Exception as e:
                flash(f'❌ Erro ao atualizar tarefa: {str(e)}', 'error')
                return render_template('update.html', task=task)
        else:
            flash('⚠️ A descrição da tarefa não pode estar vazia!', 'warning')
            return render_template('update.html', task=task)
    
    return render_template('update.html', task=task)

@app.route('/complete/<int:id>')
def complete_task(id):
    task = Tasks.query.get_or_404(id)
    old_status = task.completed
    task.completed = not task.completed
    
    try:
        db.session.commit()
        if task.completed:
            flash(f'✅ Tarefa "{task.description}" marcada como concluída!', 'success')
        else:
            flash(f'↶ Tarefa "{task.description}" reaberta!', 'info')
        return redirect('/')
    except Exception as e:
        flash(f'❌ Erro ao atualizar tarefa: {str(e)}', 'error')
        return redirect('/')

# Rota para limpar todas as tarefas concluídas
@app.route('/clear-completed')
def clear_completed():
    try:
        # Contar quantas tarefas serão removidas
        completed_count = Tasks.query.filter_by(completed=True).count()
        
        if completed_count > 0:
            Tasks.query.filter_by(completed=True).delete()
            db.session.commit()
            flash(f'🧹 {completed_count} tarefa(s) concluída(s) removida(s)!', 'success')
        else:
            flash('ℹ️ Nenhuma tarefa concluída para remover.', 'info')
        
        return redirect('/')
    except Exception as e:
        flash(f'❌ Erro ao limpar tarefas concluídas: {str(e)}', 'error')
        return redirect('/')

# Rota para marcar todas as tarefas como concluídas
@app.route('/complete-all')
def complete_all():
    try:
        pending_tasks = Tasks.query.filter_by(completed=False).all()
        
        if pending_tasks:
            for task in pending_tasks:
                task.completed = True
            db.session.commit()
            flash(f'✅ {len(pending_tasks)} tarefa(s) marcada(s) como concluída(s)!', 'success')
        else:
            flash('ℹ️ Todas as tarefas já estão concluídas!', 'info')
        
        return redirect('/')
    except Exception as e:
        flash(f'❌ Erro ao marcar tarefas como concluídas: {str(e)}', 'error')
        return redirect('/')

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5153)