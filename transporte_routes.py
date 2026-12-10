# transporte_routes.py

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_from_directory, current_app, make_response
from functools import wraps
from sqlalchemy.orm import joinedload
from sqlalchemy import text
from datetime import datetime, time
import os
import uuid
import io

from extensions import db, bcrypt
from models import RotaTransporte, AlunoTransporte, Servidor, Veiculo, TrechoRota, MotoristaContratado, FolhaPagamentoContratado
from utils import login_required, fleet_required, role_required, cabecalho_e_rodape

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


import requests
import json
from flask import jsonify

# O resto do arquivo continua exatamente igual...
transporte_bp = Blueprint(
    'transporte', 
    __name__, 
    template_folder='templates', 
    url_prefix='/transporte'
)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'logged_in' not in session:
            flash('Por favor, faça login para acessar esta página.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

@transporte_bp.route('/dashboard')
@login_required
@role_required('Combustivel', 'admin')
def dashboard():
    total_rotas = RotaTransporte.query.count()
    total_alunos = AlunoTransporte.query.count()
    alunos_manha = db.session.query(db.func.sum(RotaTransporte.qtd_alunos_manha)).scalar() or 0
    alunos_tarde = db.session.query(db.func.sum(RotaTransporte.qtd_alunos_tarde)).scalar() or 0
    total_motoristas = db.session.query(RotaTransporte.motorista_cpf).distinct().count()

    return render_template('transporte_dashboard.html', 
                           total_rotas=total_rotas,
                           total_alunos=total_alunos,
                           total_motoristas=total_motoristas,
                           alunos_manha=int(alunos_manha),
                           alunos_tarde=int(alunos_tarde))

@transporte_bp.route('/rotas')
@login_required
@role_required('Combustivel', 'admin')
def listar_rotas():
    rotas = RotaTransporte.query.options(
        joinedload(RotaTransporte.motorista),
        joinedload(RotaTransporte.veiculo)
    ).order_by(RotaTransporte.id).all()
    
    return render_template('listar_rotas.html', rotas=rotas)


@transporte_bp.route('/rotas/nova', methods=['GET', 'POST'])
@login_required
@role_required('Combustivel', 'admin')
def nova_rota():
    """Cria uma nova rota de transporte."""
    rota = RotaTransporte()
    if request.method == 'POST':
        try:
            # Salva os dados principais
            rota.motorista_cpf = request.form.get('motorista_cpf')
            rota.veiculo_placa = request.form.get('veiculo_placa')
            rota.monitor_cpf = request.form.get('monitor_cpf') or None
            rota.escolas_manha = request.form.get('escolas_manha')
            rota.coordenadas_manha = request.form.get('coordenadas_manha')
            rota.escolas_tarde = request.form.get('escolas_tarde')
            rota.coordenadas_tarde = request.form.get('coordenadas_tarde')

            # --- LÓGICA PARA SALVAR NOVOS CAMPOS ---
            saida_manha_str = request.form.get('horario_saida_manha')
            volta_manha_str = request.form.get('horario_volta_manha')
            saida_tarde_str = request.form.get('horario_saida_tarde')
            volta_tarde_str = request.form.get('horario_volta_tarde')

            rota.horario_saida_manha = time.fromisoformat(saida_manha_str) if saida_manha_str else None
            rota.horario_volta_manha = time.fromisoformat(volta_manha_str) if volta_manha_str else None
            rota.horario_saida_tarde = time.fromisoformat(saida_tarde_str) if saida_tarde_str else None
            rota.horario_volta_tarde = time.fromisoformat(volta_tarde_str) if volta_tarde_str else None

            db.session.add(rota)
            db.session.commit() # Salva a rota para obter um ID

            # Função auxiliar para processar trechos
            def processar_trechos(turno, tipo_viagem):
                descricoes = request.form.getlist(f'descricao_{tipo_viagem}_{turno}[]')
                distancias = request.form.getlist(f'distancia_{tipo_viagem}_{turno}[]')
                for i in range(len(distancias)):
                    if distancias[i]:
                        trecho = TrechoRota(
                            rota_id=rota.id,
                            turno=turno,
                            tipo_viagem=tipo_viagem,
                            distancia_km=float(distancias[i].replace(',', '.')),
                            descricao=descricoes[i]
                        )
                        db.session.add(trecho)
            
            processar_trechos('manha', 'ida')
            processar_trechos('manha', 'volta')
            processar_trechos('tarde', 'ida')
            processar_trechos('tarde', 'volta')
            
            db.session.commit() # Salva os trechos
            flash('Rota criada com sucesso!', 'success')
            return redirect(url_for('transporte.listar_rotas'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ocorreu um erro ao criar a rota: {e}', 'danger')

    motoristas = Servidor.query.all()
    veiculos = Veiculo.query.all()
    return render_template('rota_form.html', rota=rota, motoristas=motoristas, veiculos=veiculos)


@transporte_bp.route('/rotas/editar/<int:rota_id>', methods=['GET', 'POST'])
@login_required
@role_required('Combustivel', 'admin')
def editar_rota(rota_id):
    """Edita uma rota de transporte existente."""
    rota = RotaTransporte.query.get_or_404(rota_id)
    if request.method == 'POST':
        try:
            # Salva os dados principais
            rota.motorista_cpf = request.form.get('motorista_cpf')
            rota.veiculo_placa = request.form.get('veiculo_placa')
            rota.monitor_cpf = request.form.get('monitor_cpf') or None
            rota.escolas_manha = request.form.get('escolas_manha')
            rota.coordenadas_manha = request.form.get('coordenadas_manha')
            rota.escolas_tarde = request.form.get('escolas_tarde')
            rota.coordenadas_tarde = request.form.get('coordenadas_tarde')

            # --- LÓGICA PARA SALVAR NOVOS CAMPOS ---
            saida_manha_str = request.form.get('horario_saida_manha')
            volta_manha_str = request.form.get('horario_volta_manha')
            saida_tarde_str = request.form.get('horario_saida_tarde')
            volta_tarde_str = request.form.get('horario_volta_tarde')

            rota.horario_saida_manha = time.fromisoformat(saida_manha_str) if saida_manha_str else None
            rota.horario_volta_manha = time.fromisoformat(volta_manha_str) if volta_manha_str else None
            rota.horario_saida_tarde = time.fromisoformat(saida_tarde_str) if saida_tarde_str else None
            rota.horario_volta_tarde = time.fromisoformat(volta_tarde_str) if volta_tarde_str else None
            
            # Limpa trechos antigos antes de adicionar os novos
            TrechoRota.query.filter_by(rota_id=rota.id).delete()

            # Função auxiliar para processar trechos
            def processar_trechos(turno, tipo_viagem):
                descricoes = request.form.getlist(f'descricao_{tipo_viagem}_{turno}[]')
                distancias = request.form.getlist(f'distancia_{tipo_viagem}_{turno}[]')
                for i in range(len(distancias)):
                    if distancias[i]:
                        trecho = TrechoRota(
                            rota_id=rota.id,
                            turno=turno,
                            tipo_viagem=tipo_viagem,
                            distancia_km=float(distancias[i].replace(',', '.')),
                            descricao=descricoes[i]
                        )
                        db.session.add(trecho)
            
            processar_trechos('manha', 'ida')
            processar_trechos('manha', 'volta')
            processar_trechos('tarde', 'ida')
            processar_trechos('tarde', 'volta')

            db.session.commit()
            flash('Rota atualizada com sucesso!', 'success')
            return redirect(url_for('transporte.listar_rotas'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao editar a rota: {e}', 'danger')

    # Lógica para carregar dados para o formulário (GET)
    trechos_ida_manha = [t for t in rota.trechos if t.turno == 'manha' and t.tipo_viagem == 'ida']
    trechos_volta_manha = [t for t in rota.trechos if t.turno == 'manha' and t.tipo_viagem == 'volta']
    trechos_ida_tarde = [t for t in rota.trechos if t.turno == 'tarde' and t.tipo_viagem == 'ida']
    trechos_volta_tarde = [t for t in rota.trechos if t.turno == 'tarde' and t.tipo_viagem == 'volta']
    motoristas = Servidor.query.all()
    veiculos = Veiculo.query.all()
    return render_template('rota_form.html', rota=rota, motoristas=motoristas, veiculos=veiculos,
                           trechos_ida_manha=trechos_ida_manha, trechos_volta_manha=trechos_volta_manha,
                           trechos_ida_tarde=trechos_ida_tarde, trechos_volta_tarde=trechos_volta_tarde)
    
@transporte_bp.route('/rotas/detalhes/<int:rota_id>', methods=['GET', 'POST'])
@login_required
@role_required('Combustivel', 'admin')
def detalhes_rota(rota_id):
    rota = RotaTransporte.query.options(
        joinedload(RotaTransporte.alunos),
        joinedload(RotaTransporte.trechos)
    ).get_or_404(rota_id)

    if request.method == 'POST':
        try:
            # Coleta de dados do formulário
            nome_completo = request.form.get('nome_completo')
            data_nascimento_str = request.form.get('data_nascimento')
            ano_estudo = request.form.get('ano_estudo')
            turno = request.form.get('turno')
            escola = request.form.get('escola')
            zona = request.form.get('zona')
            nome_responsavel = request.form.get('nome_responsavel')
            telefone_responsavel = request.form.get('telefone_responsavel')
            endereco_aluno = request.form.get('endereco_aluno')

            # Validação simples
            if not all([nome_completo, data_nascimento_str, ano_estudo, turno, escola, zona, nome_responsavel, telefone_responsavel, endereco_aluno]):
                flash('Todos os campos marcados com * são obrigatórios.', 'danger')
                return redirect(url_for('transporte.detalhes_rota', rota_id=rota_id))
            
            data_nascimento = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date()

            novo_aluno = AlunoTransporte(
                nome_completo=nome_completo,
                data_nascimento=data_nascimento,
                ano_estudo=ano_estudo,
                turno=turno,
                escola=escola,
                zona=zona,
                nome_responsavel=nome_responsavel,
                telefone_responsavel=telefone_responsavel,
                endereco_aluno=endereco_aluno,
                rota_id=rota.id,
                sexo=request.form.get('sexo'),
                cor=request.form.get('cor'),
                nivel_ensino=request.form.get('nivel_ensino'),
                possui_deficiencia='possui_deficiencia' in request.form,
                tipo_deficiencia=request.form.get('tipo_deficiencia') if 'possui_deficiencia' in request.form else None
            )

            db.session.add(novo_aluno)
            db.session.flush()  # Garante que o novo aluno seja contado abaixo

            # Atualiza a contagem de alunos na rota
            rota.qtd_alunos_manha = AlunoTransporte.query.filter_by(rota_id=rota.id, turno='Manhã').count()
            rota.qtd_alunos_tarde = AlunoTransporte.query.filter_by(rota_id=rota.id, turno='Tarde').count()

            db.session.commit()
            flash(f'Aluno "{nome_completo}" adicionado à rota com sucesso!', 'success')

        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar aluno: {e}', 'danger')

        return redirect(url_for('transporte.detalhes_rota', rota_id=rota_id))

    # Lógica para o método GET (exibição da página)
    trechos_ida_manha = [t for t in rota.trechos if t.turno == 'manha' and t.tipo_viagem == 'ida']
    trechos_volta_manha = [t for t in rota.trechos if t.turno == 'manha' and t.tipo_viagem == 'volta']
    trechos_ida_tarde = [t for t in rota.trechos if t.turno == 'tarde' and t.tipo_viagem == 'ida']
    trechos_volta_tarde = [t for t in rota.trechos if t.turno == 'tarde' and t.tipo_viagem == 'volta']

    total_km_ida_manha = sum(t.distancia_km for t in trechos_ida_manha)
    total_km_volta_manha = sum(t.distancia_km for t in trechos_volta_manha)
    total_km_ida_tarde = sum(t.distancia_km for t in trechos_ida_tarde)
    total_km_volta_tarde = sum(t.distancia_km for t in trechos_volta_tarde)

    return render_template('detalhes_rota.html', rota=rota,
                           trechos_ida_manha=trechos_ida_manha,
                           trechos_volta_manha=trechos_volta_manha,
                           trechos_ida_tarde=trechos_ida_tarde,
                           trechos_volta_tarde=trechos_volta_tarde,
                           total_km_ida_manha=total_km_ida_manha,
                           total_km_volta_manha=total_km_volta_manha,
                           total_km_ida_tarde=total_km_ida_tarde,
                           total_km_volta_tarde=total_km_volta_tarde)
    
    
    
@transporte_bp.route('/aluno/excluir/<int:aluno_id>')
@login_required
@role_required('Combustivel', 'admin')
def excluir_aluno(aluno_id):
    aluno = AlunoTransporte.query.get_or_404(aluno_id)
    rota_id = aluno.rota_id # Guarda o ID da rota para o redirecionamento
    rota = RotaTransporte.query.get(rota_id)

    try:
        db.session.delete(aluno)
        db.session.flush()

        # Atualiza a contagem de alunos na rota após a exclusão
        if rota:
            rota.qtd_alunos_manha = AlunoTransporte.query.filter_by(rota_id=rota.id, turno='Manhã').count()
            rota.qtd_alunos_tarde = AlunoTransporte.query.filter_by(rota_id=rota.id, turno='Tarde').count()

        db.session.commit()
        flash('Aluno removido da rota com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao remover aluno: {e}', 'danger')

    return redirect(url_for('transporte.detalhes_rota', rota_id=rota_id))  





@transporte_bp.route('/aluno/editar/<int:aluno_id>', methods=['GET', 'POST'])
@login_required
@role_required('Combustivel', 'admin')
def editar_aluno(aluno_id):
    aluno = AlunoTransporte.query.get_or_404(aluno_id)
    rota_id = aluno.rota_id  # Guardar o ID da rota para o redirecionamento

    if request.method == 'POST':
        try:
            # Coleta todos os dados do formulário, incluindo os novos
            aluno.nome_completo = request.form.get('nome_completo')
            data_nascimento_str = request.form.get('data_nascimento')
            aluno.data_nascimento = datetime.strptime(data_nascimento_str, '%Y-%m-%d').date() if data_nascimento_str else aluno.data_nascimento
            aluno.ano_estudo = request.form.get('ano_estudo')
            aluno.turno = request.form.get('turno')
            aluno.escola = request.form.get('escola')
            aluno.zona = request.form.get('zona')
            aluno.nome_responsavel = request.form.get('nome_responsavel')
            aluno.telefone_responsavel = request.form.get('telefone_responsavel')
            aluno.endereco_aluno = request.form.get('endereco_aluno')
            aluno.sexo = request.form.get('sexo')
            aluno.cor = request.form.get('cor')
            aluno.nivel_ensino = request.form.get('nivel_ensino')
            aluno.possui_deficiencia = 'possui_deficiencia' in request.form
            aluno.tipo_deficiencia = request.form.get('tipo_deficiencia') if aluno.possui_deficiencia else None
            
            db.session.commit()
            flash('Dados do aluno atualizados com sucesso!', 'success')
            return redirect(url_for('transporte.detalhes_rota', rota_id=rota_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar dados do aluno: {e}', 'danger')

    # Para o método GET, apenas exibe o formulário de edição
    return render_template('aluno_form.html', aluno=aluno)


@transporte_bp.route('/aluno/imprimir/<int:aluno_id>')
@login_required
@role_required('Combustivel', 'admin')
def imprimir_aluno(aluno_id):
    aluno = AlunoTransporte.query.get_or_404(aluno_id)
    
    # Importações necessárias para o PDF
    from .utils import cabecalho_e_rodape_moderno
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from flask import make_response
    import io

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=3*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    story = []

    # Conteúdo do PDF
    story.append(Paragraph(f"Ficha Cadastral do Aluno", styles['h1']))
    story.append(Spacer(1, 0.5*cm))

    data_nasc = aluno.data_nascimento.strftime('%d/%m/%Y') if aluno.data_nascimento else 'Não informado'
    deficiencia_str = f"Sim ({aluno.tipo_deficiencia})" if aluno.possui_deficiencia else "Não"

    dados = [
        ['Nome Completo:', aluno.nome_completo],
        ['Data de Nascimento:', data_nasc],
        ['Sexo:', aluno.sexo or 'Não informado'],
        ['Cor/Raça:', aluno.cor or 'Não informado'],
        ['Endereço:', aluno.endereco_aluno],
        ['Escola:', aluno.escola],
        ['Nível de Ensino:', aluno.nivel_ensino or 'Não informado'],
        ['Ano/Série:', aluno.ano_estudo],
        ['Turno:', aluno.turno],
        ['Possui Deficiência:', deficiencia_str],
        ['Nome do Responsável:', aluno.nome_responsavel],
        ['Telefone do Responsável:', aluno.telefone_responsavel]
    ]

    t = Table(dados, colWidths=[5*cm, 12*cm])
    t.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey)
    ]))
    story.append(t)

    doc.build(story, onFirstPage=lambda canvas, doc: cabecalho_e_rodape_moderno(canvas, doc, "Ficha do Aluno"))
    
    buffer.seek(0)
    response = make_response(buffer.getvalue())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = f'inline; filename=Ficha_{aluno.nome_completo.replace(" ", "_")}.pdf'
    return response
    
    
@transporte_bp.route('/api/rota/<int:rota_id>/coords/<string:turno>')
@login_required
@role_required('Combustivel', 'admin')
def get_rota_coords(rota_id, turno):
    rota = RotaTransporte.query.get_or_404(rota_id)
    
    coordenadas_json = None
    if turno == 'manha':
        coordenadas_json = rota.coordenadas_manha
    elif turno == 'tarde':
        coordenadas_json = rota.coordenadas_tarde

    # Se tivermos coordenadas desenhadas, use-as
    if coordenadas_json:
        try:
            coordenadas = json.loads(coordenadas_json)
            return jsonify(coordenadas)
        except json.JSONDecodeError:
            return jsonify({'error': 'Formato de coordenadas inválido.'}), 500

    # Se não, volte para o método antigo de geocodificação do texto
    itinerario_texto = rota.itinerario_manha if turno == 'manha' else rota.itinerario_tarde
    if not itinerario_texto:
        return jsonify({'error': 'Itinerário não fornecido.'}), 404

    return jsonify(coordenadas)    
      
    
       
@transporte_bp.route('/rotas/excluir/<int:rota_id>')
@login_required
@role_required('Combustivel', 'admin')
def excluir_rota(rota_id):
    # Procura a rota pelo ID ou retorna um erro 404 se não for encontrada
    rota_para_excluir = RotaTransporte.query.get_or_404(rota_id)
    
    try:
        # Exclui a rota do banco de dados.
        # Graças à configuração 'cascade', todos os alunos desta rota também serão excluídos.
        db.session.delete(rota_para_excluir)
        
        # Confirma a transação
        db.session.commit()
        
        flash(f'Rota #{rota_id} e todos os seus alunos associados foram excluídos com sucesso!', 'success')

    except Exception as e:
        # Em caso de erro, desfaz a transação para não corromper os dados
        db.session.rollback()
        flash(f'Ocorreu um erro ao excluir a rota: {e}', 'danger')

    # Redireciona o usuário de volta para a lista de todas as rotas
    return redirect(url_for('transporte.listar_rotas'))


# ==============================================================================
# MÓDULO: MOTORISTAS CONTRATADOS DO TRANSPORTE ESCOLAR E FOLHA DE PAGAMENTO GERAL
# ==============================================================================

def _parse_valor_br(val_raw, default=0.0):
    """Converte valor monetário em formato pt-BR (ex: '1.234,56') ou decimal ('1234.56') para float."""
    if val_raw is None:
        return default
    if isinstance(val_raw, (int, float)):
        return float(val_raw)
    s = str(val_raw).strip()
    if not s:
        return default
    if ',' in s:
        s = s.replace('.', '').replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return default


def _xml_escape(texto):
    """Escapa caracteres especiais XML para renderização segura no ReportLab Paragraph."""
    return (
        str(texto or '')
        .replace('&', '&amp;')
        .replace('<', '&lt;')
        .replace('>', '&gt;')
    )


def gerar_pdf_folha_pagamento_geral(motoristas, folha, filepath):
    """Gera o arquivo PDF de folha de pagamento geral (terceirizado) contendo todos os motoristas cadastrados."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    doc = SimpleDocTemplate(
        filepath,
        pagesize=landscape(A4),
        rightMargin=1.0*cm,
        leftMargin=1.0*cm,
        topMargin=1.2*cm,
        bottomMargin=1.2*cm
    )
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#07132B')
    )
    
    subtitle_style = ParagraphStyle(
        'SubtitleStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10.5,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#2563EB')
    )
    
    header_col_style = ParagraphStyle(
        'HeaderColStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
        textColor=colors.HexColor('#1E293B')
    )
    
    cell_style = ParagraphStyle(
        'CellStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#0F172A')
    )
    
    cell_bold_style = ParagraphStyle(
        'CellBoldStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#0F172A')
    )

    obs_bold_red_style = ParagraphStyle(
        'ObsBoldRedStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#DC2626')
    )

    # TÍTULO EXATO SOLICITADO PELO USUÁRIO (SEM TIMBRE DA PREFEITURA)
    story.append(Paragraph("FOLHA DE PAGAMENTO TRANSPORTE ESCOLAR - TERCERIZADO", title_style))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(f"MÊS DE REFERÊNCIA: {_xml_escape((folha.mes_referencia or '').upper())}", subtitle_style))
    story.append(Spacer(1, 0.4*cm))

    # Banner de metadados
    cod_auth = folha.codigo_autenticacao or uuid.uuid4().hex[:12].upper()
    dt_emissao = folha.data_emissao.strftime('%d/%m/%Y às %H:%M') if folha.data_emissao else datetime.now().strftime('%d/%m/%Y às %H:%M')
    
    meta_data = [
        [
            Paragraph(f"<b>AUTENTICAÇÃO:</b> {cod_auth}", cell_style),
            Paragraph(f"<b>DATA DE EMISSÃO:</b> {dt_emissao}", cell_style),
            Paragraph(f"<b>TOTAL DE MOTORISTAS:</b> {len(motoristas)}", cell_style)
        ]
    ]
    t_meta = Table(meta_data, colWidths=[9.5*cm, 9.5*cm, 8.7*cm])
    t_meta.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#F1F5F9')),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEBELOW', (0,0), (-1,-1), 1, colors.HexColor('#CBD5E1')),
    ]))
    story.append(t_meta)
    story.append(Spacer(1, 0.5*cm))

    # Tabela principal contendo as informações solicitadas + coluna OBSERVAÇÃO (em negrito e vermelho)
    headers = [
        Paragraph("NOME", header_col_style),
        Paragraph("CPF", header_col_style),
        Paragraph("ROTA", header_col_style),
        Paragraph("AGÊNCIA", header_col_style),
        Paragraph("CONTA", header_col_style),
        Paragraph("TIPO CONTA", header_col_style),
        Paragraph("VALOR (R$)", header_col_style),
        Paragraph("VEÍCULO", header_col_style),
        Paragraph("PLACA", header_col_style),
        Paragraph("OBSERVAÇÃO", header_col_style),
    ]

    table_data = [headers]
    valor_total = 0.0

    for m in motoristas:
        if hasattr(m, 'nome'):
            m_nome = m.nome or ''
            m_cpf = m.cpf or ''
            m_rota = m.rota or ''
            m_agencia = m.agencia or ''
            m_conta = m.conta or ''
            m_tipo_conta = m.tipo_conta or ''
            v = float(m.valor_recebe or 0.0)
            m_veiculo = m.veiculo or ''
            m_placa = m.veiculo_placa or ''
            m_obs = getattr(m, 'observacao', '') or ''
        else:
            m_nome = m.get('nome', '')
            m_cpf = m.get('cpf', '')
            m_rota = m.get('rota', '')
            m_agencia = m.get('agencia', '')
            m_conta = m.get('conta', '')
            m_tipo_conta = m.get('tipo_conta', '')
            v = float(m.get('valor', 0.0))
            m_veiculo = m.get('veiculo', '')
            m_placa = m.get('veiculo_placa', '')
            m_obs = m.get('observacao', '') or ''

        m_obs_safe = _xml_escape(m_obs)
        obs_cell = (
            Paragraph(f"<b><font color='#DC2626'>{m_obs_safe}</font></b>", obs_bold_red_style)
            if m_obs_safe.strip()
            else Paragraph("", cell_style)
        )

        valor_total += v
        valor_fmt = f"R$ {v:,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")
        table_data.append([
            Paragraph(_xml_escape(m_nome), cell_bold_style),
            Paragraph(_xml_escape(m_cpf), cell_style),
            Paragraph(_xml_escape(m_rota), cell_style),
            Paragraph(_xml_escape(m_agencia), cell_style),
            Paragraph(_xml_escape(m_conta), cell_style),
            Paragraph(_xml_escape(m_tipo_conta), cell_style),
            Paragraph(valor_fmt, cell_bold_style),
            Paragraph(_xml_escape(m_veiculo), cell_style),
            Paragraph(_xml_escape(m_placa), cell_style),
            obs_cell,
        ])

    # Linha do Total Geral
    valor_total_fmt = f"R$ {valor_total:,.2f}".replace(",", "v").replace(".", ",").replace("v", ".")
    table_data.append([
        Paragraph("<b>TOTAL GERAL DA FOLHA</b>", cell_bold_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
        Paragraph(f"<b>{valor_total_fmt}</b>", cell_bold_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
        Paragraph("", cell_style),
    ])

    col_widths = [4.0*cm, 2.5*cm, 3.3*cm, 1.7*cm, 2.1*cm, 2.1*cm, 2.4*cm, 3.8*cm, 1.9*cm, 3.9*cm]
    tbl = Table(table_data, colWidths=col_widths)
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#E2E8F0')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('PADDING', (0,0), (-1,-1), 5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-2), [colors.white, colors.HexColor('#F8FAFC')]),
        ('SPAN', (0, -1), (5, -1)),
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#E2E8F0')),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 1.2*cm))

    # Assinaturas no rodapé
    linha = "______________________________________________________"
    sig_data = [
        [Paragraph(linha, cell_style), Paragraph(linha, cell_style)],
        [
            Paragraph("<b>Responsável pelo Setor de Transporte Escolar</b>", cell_style),
            Paragraph("<b>Diretoria Financeira / Controle Interno</b>", cell_style)
        ]
    ]
    t_sig = Table(sig_data, colWidths=[13.5*cm, 14.2*cm])
    t_sig.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(t_sig)

    # SEM TIMBRE DA PREFEITURA
    doc.build(story)


def executar_migracao_transporte_contratados():
    """Garante a integridade do esquema no PostgreSQL/SQLite ao adicionar novos campos."""
    try:
        db.create_all()
    except Exception:
        pass

    queries = [
        "ALTER TABLE folha_pagamento_contratado ADD COLUMN IF NOT EXISTS qtd_motoristas INTEGER DEFAULT 1;",
        "ALTER TABLE folha_pagamento_contratado ALTER COLUMN motorista_id DROP NOT NULL;",
        "ALTER TABLE folha_pagamento_contratado ADD COLUMN IF NOT EXISTS dados_json TEXT;",
        "ALTER TABLE motorista_contratado ADD COLUMN IF NOT EXISTS tem_monitor BOOLEAN DEFAULT FALSE;",
        "ALTER TABLE motorista_contratado ADD COLUMN IF NOT EXISTS monitor_nome VARCHAR(200);",
        "ALTER TABLE motorista_contratado ADD COLUMN IF NOT EXISTS monitor_cpf VARCHAR(14);",
        "ALTER TABLE motorista_contratado ADD COLUMN IF NOT EXISTS ativo BOOLEAN DEFAULT TRUE;",
    ]

    for q in queries:
        try:
            db.session.execute(text(q))
            db.session.commit()
        except Exception:
            db.session.rollback()


@transporte_bp.route('/motoristas-contratados')
@login_required
@role_required('Combustivel', 'admin')
def motoristas_contratados():
    """Exibe a dashboard elegante de motoristas contratados e folhas de pagamento."""
    executar_migracao_transporte_contratados()

    motoristas = MotoristaContratado.query.order_by(MotoristaContratado.nome.asc()).all()
    folhas = FolhaPagamentoContratado.query.order_by(FolhaPagamentoContratado.data_emissao.desc()).all()
    rotas_existentes = RotaTransporte.query.all()

    total_motoristas = len(motoristas)
    total_ativos = sum(1 for m in motoristas if getattr(m, 'ativo', True))
    total_com_monitor = sum(1 for m in motoristas if m.tem_monitor)
    folha_mensal_total = sum(m.valor_recebe for m in motoristas if getattr(m, 'ativo', True))
    total_folhas_geradas = len(folhas)

    return render_template(
        'motoristas_contratados.html',
        motoristas=motoristas,
        folhas=folhas,
        rotas_existentes=rotas_existentes,
        total_motoristas=total_motoristas,
        total_ativos=total_ativos,
        total_com_monitor=total_com_monitor,
        folha_mensal_total=folha_mensal_total,
        total_folhas_geradas=total_folhas_geradas
    )


@transporte_bp.route('/motoristas-contratados/salvar', methods=['POST'])
@login_required
@role_required('Combustivel', 'admin')
def salvar_motorista_contratado():
    """Cadastra ou atualiza um motorista contratado do transporte escolar."""
    try:
        motorista_id = request.form.get('id')
        nome = request.form.get('nome', '').strip()
        cpf = request.form.get('cpf', '').strip()
        rota = request.form.get('rota', '').strip()
        ativo = request.form.get('ativo') in ['on', 'true', '1', True]
        tem_monitor = request.form.get('tem_monitor') in ['on', 'true', '1', True]
        
        monitor_nome = request.form.get('monitor_nome', '').strip() if tem_monitor else None
        monitor_cpf = request.form.get('monitor_cpf', '').strip() if tem_monitor else None
        
        veiculo = request.form.get('veiculo', '').strip()
        veiculo_placa = request.form.get('veiculo_placa', '').strip().upper()
        
        banco = request.form.get('banco', '').strip()
        agencia = request.form.get('agencia', '').strip()
        conta = request.form.get('conta', '').strip()
        tipo_conta = request.form.get('tipo_conta', '').strip()
        
        valor_str = request.form.get('valor_recebe', '0').replace('.', '').replace(',', '.')
        try:
            valor_recebe = float(valor_str)
        except ValueError:
            valor_recebe = 0.0

        if motorista_id:
            motorista = MotoristaContratado.query.get_or_404(int(motorista_id))
            flash_msg = f'Motorista Contratado "{nome}" atualizado com sucesso!'
        else:
            motorista = MotoristaContratado()
            db.session.add(motorista)
            flash_msg = f'Motorista Contratado "{nome}" cadastrado com sucesso!'

        motorista.nome = nome
        motorista.cpf = cpf
        motorista.rota = rota
        motorista.ativo = ativo
        motorista.tem_monitor = tem_monitor
        motorista.monitor_nome = monitor_nome
        motorista.monitor_cpf = monitor_cpf
        motorista.veiculo = veiculo
        motorista.veiculo_placa = veiculo_placa
        motorista.banco = banco
        motorista.agencia = agencia
        motorista.conta = conta
        motorista.tipo_conta = tipo_conta
        motorista.valor_recebe = valor_recebe

        db.session.commit()
        flash(flash_msg, 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar motorista contratado: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados'))


@transporte_bp.route('/motoristas-contratados/toggle-status/<int:id>', methods=['POST', 'GET'])
@login_required
@role_required('Combustivel', 'admin')
def toggle_status_motorista(id):
    """Alterna o status do motorista entre Ativo e Inativo."""
    try:
        motorista = MotoristaContratado.query.get_or_404(id)
        motorista.ativo = not getattr(motorista, 'ativo', True)
        db.session.commit()
        status_str = "ativado" if motorista.ativo else "desativado"
        flash(f'Motorista "{motorista.nome}" foi {status_str} com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao alterar status do motorista: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados'))


@transporte_bp.route('/motoristas-contratados/excluir/<int:id>', methods=['POST', 'GET'])
@login_required
@role_required('Combustivel', 'admin')
def excluir_motorista_contratado(id):
    """Exclui um motorista contratado."""
    try:
        motorista = MotoristaContratado.query.get_or_404(id)
        nome = motorista.nome
        db.session.delete(motorista)
        db.session.commit()
        flash(f'Motorista Contratado "{nome}" excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir motorista contratado: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados'))


@transporte_bp.route('/motoristas-contratados/gerar-folha', methods=['POST'])
@login_required
@role_required('Combustivel', 'admin')
def gerar_folha_pagamento():
    """Gera a folha de pagamento geral em PDF para todos ou motoristas selecionados com valores ajustados."""
    try:
        mes_referencia = request.form.get('mes_referencia', '').strip() or datetime.now().strftime('%B / %Y').capitalize()
        ids_selecionados_raw = request.form.getlist('motoristas_selecionados')

        if not ids_selecionados_raw:
            flash('Selecione pelo menos um motorista para gerar a folha de pagamento.', 'warning')
            return redirect(url_for('transporte.motoristas_contratados'))

        ids_selecionados = [int(i) for i in ids_selecionados_raw if str(i).isdigit()]
        motoristas_banco = MotoristaContratado.query.filter(MotoristaContratado.id.in_(ids_selecionados)).order_by(MotoristaContratado.nome.asc()).all()

        if not motoristas_banco:
            flash('Nenhum motorista contratado cadastrado foi selecionado.', 'warning')
            return redirect(url_for('transporte.motoristas_contratados'))

        itens_dados = []
        valor_total = 0.0

        for m in motoristas_banco:
            val_raw = request.form.get(f'valor_motorista_{m.id}', '')
            v = max(0.0, _parse_valor_br(val_raw, float(m.valor_recebe or 0.0)))

            obs_motorista = request.form.get(f'obs_motorista_{m.id}', '').strip()

            valor_total += v
            itens_dados.append({
                'id': m.id,
                'nome': m.nome or '',
                'cpf': m.cpf or '',
                'rota': m.rota or '',
                'banco': m.banco or '',
                'agencia': m.agencia or '',
                'conta': m.conta or '',
                'tipo_conta': m.tipo_conta or '',
                'valor': v,
                'veiculo': m.veiculo or '',
                'veiculo_placa': m.veiculo_placa or '',
                'observacao': obs_motorista
            })

        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'folhas_pagamento')
        os.makedirs(upload_dir, exist_ok=True)

        cod_auth = uuid.uuid4().hex[:12].upper()
        safe_mes = "".join(c for c in mes_referencia if c.isalnum() or c in ('_', '-')).replace(" ", "_")
        filename = f"Folha_Geral_Tercerizado_{safe_mes}_{cod_auth}.pdf"
        filepath = os.path.join(upload_dir, filename)

        dados_json_str = json.dumps(itens_dados, ensure_ascii=False)

        nova_folha = FolhaPagamentoContratado(
            motorista_id=None,
            mes_referencia=mes_referencia,
            data_emissao=datetime.utcnow(),
            valor=valor_total,
            arquivo_pdf=filename,
            codigo_autenticacao=cod_auth,
            qtd_motoristas=len(itens_dados),
            dados_json=dados_json_str
        )
        db.session.add(nova_folha)
        db.session.flush()

        gerar_pdf_folha_pagamento_geral(itens_dados, nova_folha, filepath)

        db.session.commit()
        flash(f'Folha de Pagamento Geral (Tercerizado) de {mes_referencia} gerada com sucesso ({len(itens_dados)} motoristas)!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao gerar folha de pagamento: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))


@transporte_bp.route('/motoristas-contratados/folha/<int:id>/dados', methods=['GET'])
@login_required
@role_required('Combustivel', 'admin')
def obter_dados_folha_pagamento(id):
    """Retorna os dados salvos da folha de pagamento e os motoristas cadastrados para o modal de edição."""
    folha = FolhaPagamentoContratado.query.get_or_404(id)
    motoristas_cadastrados = MotoristaContratado.query.order_by(MotoristaContratado.nome.asc()).all()

    itens_salvos = []
    if folha.dados_json:
        try:
            parsed = json.loads(folha.dados_json)
            if isinstance(parsed, list):
                itens_salvos = parsed
        except Exception:
            itens_salvos = []
    else:
        # Fallback para folhas antigas sem dados_json
        itens_salvos = [
            {
                'id': m.id,
                'nome': m.nome or '',
                'cpf': m.cpf or '',
                'rota': m.rota or '',
                'banco': m.banco or '',
                'agencia': m.agencia or '',
                'conta': m.conta or '',
                'tipo_conta': m.tipo_conta or '',
                'valor': float(m.valor_recebe or 0.0),
                'veiculo': m.veiculo or '',
                'veiculo_placa': m.veiculo_placa or '',
                'observacao': ''
            }
            for m in motoristas_cadastrados
        ]

    salvos_por_id = {}
    salvos_por_cpf = {}
    for idx, item in enumerate(itens_salvos):
        if not isinstance(item, dict):
            continue
        item_id = item.get('id')
        if item_id is not None and str(item_id).isdigit():
            salvos_por_id[int(item_id)] = (idx, item)
        cpf_norm = ''.join(ch for ch in str(item.get('cpf', '') or '') if ch.isdigit())
        if cpf_norm and cpf_norm not in salvos_por_cpf:
            salvos_por_cpf[cpf_norm] = (idx, item)

    indices_usados = set()
    linhas = []
    tem_diferenca_cadastro = False
    campos_cadastrais = ['nome', 'cpf', 'rota', 'banco', 'agencia', 'conta', 'tipo_conta', 'veiculo', 'veiculo_placa']

    for m in motoristas_cadastrados:
        cadastro_dict = {
            'id': m.id,
            'nome': m.nome or '',
            'cpf': m.cpf or '',
            'rota': m.rota or '',
            'banco': m.banco or '',
            'agencia': m.agencia or '',
            'conta': m.conta or '',
            'tipo_conta': m.tipo_conta or '',
            'veiculo': m.veiculo or '',
            'veiculo_placa': m.veiculo_placa or '',
            'valor_recebe': float(m.valor_recebe or 0.0),
        }

        match = salvos_por_id.get(m.id)
        if not match:
            cpf_m = ''.join(ch for ch in str(m.cpf or '') if ch.isdigit())
            if cpf_m and cpf_m in salvos_por_cpf and salvos_por_cpf[cpf_m][0] not in indices_usados:
                match = salvos_por_cpf[cpf_m]

        if match:
            idx, salvo = match
            indices_usados.add(idx)
            linha = {
                'id': m.id,
                'selecionado': True,
                'removido': False,
                'ativo': bool(getattr(m, 'ativo', True)),
                'nome': salvo.get('nome', m.nome or ''),
                'cpf': salvo.get('cpf', m.cpf or ''),
                'rota': salvo.get('rota', m.rota or ''),
                'banco': salvo.get('banco', m.banco or ''),
                'agencia': salvo.get('agencia', m.agencia or ''),
                'conta': salvo.get('conta', m.conta or ''),
                'tipo_conta': salvo.get('tipo_conta', m.tipo_conta or ''),
                'veiculo': salvo.get('veiculo', m.veiculo or ''),
                'veiculo_placa': salvo.get('veiculo_placa', m.veiculo_placa or ''),
                'valor': float(_parse_valor_br(salvo.get('valor'), float(m.valor_recebe or 0.0))),
                'observacao': salvo.get('observacao', '') or '',
                'cadastro_atual': cadastro_dict,
            }
            if any(str(linha[c] or '').strip() != str(cadastro_dict[c] or '').strip() for c in campos_cadastrais):
                tem_diferenca_cadastro = True
        else:
            linha = {
                'id': m.id,
                'selecionado': False,
                'removido': False,
                'ativo': bool(getattr(m, 'ativo', True)),
                'nome': m.nome or '',
                'cpf': m.cpf or '',
                'rota': m.rota or '',
                'banco': m.banco or '',
                'agencia': m.agencia or '',
                'conta': m.conta or '',
                'tipo_conta': m.tipo_conta or '',
                'veiculo': m.veiculo or '',
                'veiculo_placa': m.veiculo_placa or '',
                'valor': float(m.valor_recebe or 0.0),
                'observacao': '',
                'cadastro_atual': cadastro_dict,
            }
        linhas.append(linha)

    # Motoristas que estavam na folha mas foram excluídos do cadastro
    for idx, salvo in enumerate(itens_salvos):
        if idx in indices_usados or not isinstance(salvo, dict):
            continue
        linhas.append({
            'id': salvo.get('id'),
            'selecionado': True,
            'removido': True,
            'ativo': False,
            'nome': salvo.get('nome', ''),
            'cpf': salvo.get('cpf', ''),
            'rota': salvo.get('rota', ''),
            'banco': salvo.get('banco', ''),
            'agencia': salvo.get('agencia', ''),
            'conta': salvo.get('conta', ''),
            'tipo_conta': salvo.get('tipo_conta', ''),
            'veiculo': salvo.get('veiculo', ''),
            'veiculo_placa': salvo.get('veiculo_placa', ''),
            'valor': float(_parse_valor_br(salvo.get('valor'), 0.0)),
            'observacao': salvo.get('observacao', '') or '',
            'cadastro_atual': None,
        })

    linhas.sort(key=lambda x: (x['nome'] or '').lower())

    return jsonify({
        'id': folha.id,
        'mes_referencia': folha.mes_referencia or '',
        'codigo_autenticacao': folha.codigo_autenticacao or f'AUT-{folha.id}',
        'data_emissao': folha.data_emissao.strftime('%d/%m/%Y %H:%M') if folha.data_emissao else '',
        'tem_diferenca_cadastro': tem_diferenca_cadastro,
        'linhas': linhas
    })


@transporte_bp.route('/motoristas-contratados/folha/<int:id>/editar', methods=['POST'])
@login_required
@role_required('Combustivel', 'admin')
def editar_folha_pagamento(id):
    """Atualiza uma folha de pagamento já gerada e regera o arquivo PDF."""
    try:
        folha = FolhaPagamentoContratado.query.get_or_404(id)
        mes_referencia = request.form.get('mes_referencia', '').strip() or folha.mes_referencia
        itens_json_raw = request.form.get('itens_json', '').strip()

        if not itens_json_raw:
            flash('Selecione pelo menos um motorista para salvar a folha de pagamento.', 'warning')
            return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))

        try:
            itens_raw = json.loads(itens_json_raw)
        except Exception:
            flash('Dados inválidos enviados para edição da folha de pagamento.', 'danger')
            return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))

        if not isinstance(itens_raw, list) or len(itens_raw) == 0:
            flash('Selecione pelo menos um motorista para salvar a folha de pagamento.', 'warning')
            return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))

        itens_dados = []
        valor_total = 0.0

        for item in itens_raw:
            if not isinstance(item, dict):
                continue
            v = max(0.0, _parse_valor_br(item.get('valor', 0.0), 0.0))
            valor_total += v
            raw_id = item.get('id')
            item_id = int(raw_id) if raw_id is not None and str(raw_id).isdigit() else None

            itens_dados.append({
                'id': item_id,
                'nome': str(item.get('nome', '') or '').strip(),
                'cpf': str(item.get('cpf', '') or '').strip(),
                'rota': str(item.get('rota', '') or '').strip(),
                'banco': str(item.get('banco', '') or '').strip(),
                'agencia': str(item.get('agencia', '') or '').strip(),
                'conta': str(item.get('conta', '') or '').strip(),
                'tipo_conta': str(item.get('tipo_conta', '') or '').strip(),
                'valor': v,
                'veiculo': str(item.get('veiculo', '') or '').strip(),
                'veiculo_placa': str(item.get('veiculo_placa', '') or '').strip().upper(),
                'observacao': str(item.get('observacao', '') or '').strip(),
            })

        if not itens_dados:
            flash('Selecione pelo menos um motorista para salvar a folha de pagamento.', 'warning')
            return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))

        itens_dados.sort(key=lambda x: x['nome'].lower())

        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'folhas_pagamento')
        os.makedirs(upload_dir, exist_ok=True)

        cod_auth = folha.codigo_autenticacao or uuid.uuid4().hex[:12].upper()
        safe_mes = "".join(c for c in mes_referencia if c.isalnum() or c in ('_', '-')).replace(" ", "_")
        new_filename = f"Folha_Geral_Tercerizado_{safe_mes}_{cod_auth}.pdf"
        new_filepath = os.path.join(upload_dir, new_filename)
        old_filename = folha.arquivo_pdf
        old_filepath = os.path.join(upload_dir, old_filename) if old_filename else None

        folha.mes_referencia = mes_referencia
        folha.data_emissao = datetime.utcnow()
        folha.valor = valor_total
        folha.arquivo_pdf = new_filename
        folha.codigo_autenticacao = cod_auth
        folha.qtd_motoristas = len(itens_dados)
        folha.dados_json = json.dumps(itens_dados, ensure_ascii=False)

        gerar_pdf_folha_pagamento_geral(itens_dados, folha, new_filepath)

        if old_filepath and old_filepath != new_filepath and os.path.exists(old_filepath):
            try:
                os.remove(old_filepath)
            except OSError:
                pass

        db.session.commit()
        flash(f'Folha de Pagamento de {mes_referencia} atualizada com sucesso ({len(itens_dados)} motoristas)!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao atualizar folha de pagamento: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))


@transporte_bp.route('/motoristas-contratados/folha/<filename>')
@login_required
@role_required('Combustivel', 'admin')
def download_folha_pagamento(filename):
    """Download/visualização do PDF da folha de pagamento gerada. Regenera em tempo de execução se o arquivo não existir em disco."""
    upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'folhas_pagamento')
    filepath = os.path.join(upload_dir, filename)

    if not os.path.exists(filepath):
        folha = FolhaPagamentoContratado.query.filter_by(arquivo_pdf=filename).first()
        if folha:
            if folha.dados_json:
                try:
                    motoristas_dados = json.loads(folha.dados_json)
                except Exception:
                    motoristas_dados = []
            else:
                motoristas_dados = MotoristaContratado.query.order_by(MotoristaContratado.nome.asc()).all()

            try:
                gerar_pdf_folha_pagamento_geral(motoristas_dados, folha, filepath)
            except Exception as e:
                current_app.logger.error(f"Erro ao recriar PDF da folha: {e}")

    if os.path.exists(filepath):
        response = make_response(send_from_directory(upload_dir, filename, as_attachment=False))
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    else:
        flash('Arquivo de folha de pagamento não encontrado e não pôde ser reconstruído.', 'danger')
        return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))


@transporte_bp.route('/motoristas-contratados/folha/<int:id>/excluir', methods=['POST', 'GET'])
@login_required
@role_required('Combustivel', 'admin')
def excluir_folha_pagamento(id):
    """Exclui um registro de folha de pagamento gerada e seu arquivo PDF."""
    try:
        folha = FolhaPagamentoContratado.query.get_or_404(id)
        upload_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], 'folhas_pagamento')
        filepath = os.path.join(upload_dir, folha.arquivo_pdf)

        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except OSError:
                pass

        db.session.delete(folha)
        db.session.commit()
        flash('Arquivo de folha de pagamento excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir folha de pagamento: {e}', 'danger')

    return redirect(url_for('transporte.motoristas_contratados', tab='folhas'))
