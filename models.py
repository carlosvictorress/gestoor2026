# models.py

# from .extensions import db
from datetime import datetime, time, date
from extensions import db
# --- SEUS MODELOS ---


class Log(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    username = db.Column(db.String(80), nullable=False)
    action = db.Column(db.String(255), nullable=False)
    ip_address = db.Column(db.String(45))


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)

    # --- ALTERAÇÃO AQUI ---
    # Remova o 'unique=True' desta linha
    email = db.Column(db.String(120), nullable=False) 
    # --------------------

    password_hash = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), nullable=False, default="operador")

    # Relação com a Secretaria
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=True) 
    secretaria = db.relationship('Secretaria', backref='usuarios')

    # Relação com as Notas
    notas = db.relationship(
        "Nota", backref="autor", lazy=True, cascade="all, delete-orphan"
    )

    # Controle de acesso e monitoramento online (Controle do Sistema)
    ativo = db.Column(db.Boolean, nullable=True, default=True)
    ultimo_acesso = db.Column(db.DateTime, nullable=True)
    ultima_rota = db.Column(db.String(150), nullable=True)

    # --- ADICIONE ESTE BLOCO NO FINAL DA CLASSE ---
    __table_args__ = (
        db.UniqueConstraint('email', name='uq_user_email'),
    )


class Servidor(db.Model):
    __tablename__ = "servidor"
    num_contrato = db.Column(db.String(50), primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=True)
    rg = db.Column(db.String(20))
    data_nascimento = db.Column(db.Date, nullable=True)
    nome_mae = db.Column(db.String(200), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    pis_pasep = db.Column(db.String(20), nullable=True)
    tipo_vinculo = db.Column(db.String(50), nullable=True)
    local_trabalho = db.Column(db.String(150), nullable=True)
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True)
    escola_vinculada = db.relationship('Escola', foreign_keys=[escola_id])
    classe_nivel = db.Column(db.String(50), nullable=True)
    num_contra_cheque = db.Column(db.String(50), nullable=True)
    nacionalidade = db.Column(db.String(50), default="brasileira")
    estado_civil = db.Column(db.String(50), default="solteiro(a)")
    telefone = db.Column(db.String(20))
    endereco = db.Column(db.String(250))
    funcao = db.Column(db.String(100))
    lotacao = db.Column(db.String(100))
    carga_horaria = db.Column(db.String(50))
    remuneracao = db.Column(db.Float)
    dados_bancarios = db.Column(db.String(200))
    data_inicio = db.Column(db.Date, nullable=True)
    data_saida = db.Column(db.Date, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    foto_filename = db.Column(db.String(500), nullable=True)
    face_encoding = db.Column(db.Text, nullable=True) # Armazenará o encoding como um JSON string
    num_contrato_gerado = db.Column(db.String(10), unique=True, nullable=True)
    
    # Relação com a Secretaria
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=True) 
    secretaria = db.relationship('Secretaria', backref='servidores_vinculados')# Alterado para True temporariamente

    # Relações existentes
    documentos = db.relationship(
        "Documento", backref="servidor", lazy=True, cascade="all, delete-orphan"
    )


class Veiculo(db.Model):
    placa = db.Column(db.String(10), primary_key=True)
    modelo = db.Column(db.String(100), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    ano_fabricacao = db.Column(db.Integer)
    ano_modelo = db.Column(db.Integer)
    orgao = db.Column(db.String(150))
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=False)
    secretaria = db.relationship('Secretaria', backref='veiculos')
    abastecimentos = db.relationship(
        "Abastecimento", backref="veiculo", lazy=True, cascade="all, delete-orphan"
    )
    manutencoes = db.relationship(
        "Manutencao",
        backref="veiculo_manutencao",
        lazy=True,
        cascade="all, delete-orphan",
    )
    # CORREÇÃO: Adicionado o relacionamento inverso para a rota
    rota = db.relationship("RotaTransporte", back_populates="veiculo", uselist=False)
    autorizacao_detran = db.Column(db.String(50), nullable=True)
    validade_autorizacao = db.Column(db.Date, nullable=True)
    renavam = db.Column(db.String(50), nullable=True)
    certificado_tacografo = db.Column(db.String(50), nullable=True)
    data_emissao_tacografo = db.Column(db.Date, nullable=True)
    validade_tacografo = db.Column(db.Date, nullable=True)
    extintor_incendio = db.Column(db.String(50), nullable=True)
    validade_extintor = db.Column(db.Date, nullable=True)


class PostoCombustivel(db.Model):
    __tablename__ = "posto_combustivel"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    cnpj = db.Column(db.String(30), nullable=True)
    endereco = db.Column(db.String(200), nullable=True)
    telefone = db.Column(db.String(30), nullable=True)
    preco_gasolina_comum = db.Column(db.Float, nullable=False, default=5.89)
    preco_gasolina_aditivada = db.Column(db.Float, nullable=False, default=6.09)
    preco_diesel_s10 = db.Column(db.Float, nullable=False, default=6.19)
    preco_diesel_comum = db.Column(db.Float, nullable=False, default=6.05)
    preco_etanol = db.Column(db.Float, nullable=False, default=4.39)
    ativo = db.Column(db.Boolean, default=True)

    def obter_preco_combustivel(self, tipo_combustivel):
        t = (tipo_combustivel or "").strip().lower()
        if "aditivada" in t:
            return self.preco_gasolina_aditivada or 0.0
        elif "gasolina" in t:
            return self.preco_gasolina_comum or 0.0
        elif "s10" in t or "s-10" in t:
            return self.preco_diesel_s10 or 0.0
        elif "diesel" in t:
            return self.preco_diesel_comum or 0.0
        elif "etanol" in t or "alcool" in t or "álcool" in t:
            return self.preco_etanol or 0.0
        return self.preco_gasolina_comum or 0.0


class Abastecimento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    codigo_ordem = db.Column(db.String(20), nullable=True)
    data = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    quilometragem = db.Column(db.Float, nullable=False, default=0.0)
    tipo_combustivel = db.Column(db.String(50), nullable=False)
    litros = db.Column(db.Float, nullable=False, default=0.0)
    valor_litro = db.Column(db.Float, nullable=False, default=0.0)
    valor_total = db.Column(db.Float, nullable=False, default=0.0)
    veiculo_placa = db.Column(
        db.String(10), db.ForeignKey("veiculo.placa"), nullable=False
    )
    motorista_id = db.Column(db.Integer, db.ForeignKey("motorista.id"), nullable=False)
    motorista = db.relationship(
        "Motorista", backref=db.backref("abastecimentos", lazy=True)
    )
    posto_id = db.Column(db.Integer, db.ForeignKey("posto_combustivel.id"), nullable=True)
    posto = db.relationship("PostoCombustivel", backref=db.backref("abastecimentos", lazy=True))
    completar_tanque = db.Column(db.String(10), nullable=True, default="SIM")
    status = db.Column(db.String(20), nullable=True, default="CONCLUIDO")
    solicitante = db.Column(db.String(80), nullable=True)
    secretaria_id = db.Column(db.Integer, db.ForeignKey("secretaria.id"), nullable=True)
    secretaria_rel = db.relationship("Secretaria", foreign_keys=[secretaria_id])
    observacao = db.Column(db.Text, nullable=True)
    baixado_por = db.Column(db.String(80), nullable=True)
    data_baixa = db.Column(db.DateTime, nullable=True)


class Manutencao(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.Date, nullable=False)
    quilometragem = db.Column(db.Float, nullable=False)
    tipo_servico = db.Column(db.String(150), nullable=False)
    custo = db.Column(db.Float, nullable=False)
    descricao = db.Column(db.Text, nullable=True)
    oficina = db.Column(db.String(150), nullable=True)
    veiculo_placa = db.Column(
        db.String(10), db.ForeignKey("veiculo.placa"), nullable=False
    )


class Requerimento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    autoridade_dirigida = db.Column(db.String(200), nullable=False)
    servidor_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=False
    )
    servidor = db.relationship(
        "Servidor", backref=db.backref("requerimentos", lazy=True)
    )
    tipo_documento = db.Column(db.String(50), default='Requerimento')
    natureza = db.Column(db.String(100), nullable=False)
    natureza_outro = db.Column(db.String(255), nullable=True)
    data_admissao = db.Column(db.Date, nullable=True)
    data_inicio_requerimento = db.Column(db.Date, nullable=False)
    duracao = db.Column(db.String(50), nullable=True)
    periodo_aquisitivo = db.Column(db.String(20), nullable=True)
    data_retorno_trabalho = db.Column(db.Date, nullable=True)
    data_conclusao = db.Column(db.Date, nullable=True)
    informacoes_complementares = db.Column(db.Text, nullable=True)
    parecer_juridico = db.Column(db.Text, nullable=True)
    data_criacao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=False, default="Em Análise")


class Nota(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(120), nullable=False)
    conteudo = db.Column(db.Text, nullable=True)
    data_criacao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class Documento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    servidor_id = db.Column(
        db.String(50), db.ForeignKey("servidor.num_contrato"), nullable=False
    )


class License(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    expiration_date = db.Column(db.DateTime, nullable=False)
    renewal_key = db.Column(db.String(100), unique=True, nullable=True)


class Ponto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    # Garanta que o String(14) seja idêntico ao definido no modelo Servidor
    servidor_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=False
    )
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    tipo = db.Column(db.String(10), nullable=False)

    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    
    # AUMENTE AQUI: URLs do Supabase são longas. Use 255 ou mais.
    foto_filename = db.Column(db.String(255), nullable=True) 
    
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), nullable=True)

    servidor_ponto = db.relationship(
        "Servidor",
        backref=db.backref("pontos", lazy=True, cascade="all, delete-orphan"),
    )
    escola = db.relationship("Escola", backref=db.backref("pontos", lazy=True))


class RotaTransporte(db.Model):
    __tablename__ = "rota_transporte"
    id = db.Column(db.Integer, primary_key=True)
    motorista_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=False
    )
    veiculo_placa = db.Column(
        db.String(10), db.ForeignKey("veiculo.placa"), nullable=False
    )
    monitor_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"), nullable=True)
    escolas_manha = db.Column(db.String(500))
    itinerario_manha = db.Column(db.Text)
    qtd_alunos_manha = db.Column(db.Integer, default=0)
    coordenadas_manha = db.Column(db.Text, nullable=True)
    escolas_tarde = db.Column(db.String(500))
    itinerario_tarde = db.Column(db.Text)
    qtd_alunos_tarde = db.Column(db.Integer, default=0)
    coordenadas_tarde = db.Column(db.Text, nullable=True)

    horario_saida_manha = db.Column(db.Time, nullable=True)
    horario_volta_manha = db.Column(db.Time, nullable=True)
    horario_saida_tarde = db.Column(db.Time, nullable=True)
    horario_volta_tarde = db.Column(db.Time, nullable=True)

    trechos = db.relationship(
        "TrechoRota", backref="rota", lazy=True, cascade="all, delete-orphan"
    )

    # CORREÇÃO: Adicionados os relacionamentos para criar os atributos .motorista, .monitor e .veiculo
    motorista = db.relationship(
        "Servidor", foreign_keys=[motorista_cpf], backref="rotas_como_motorista"
    )
    monitor = db.relationship(
        "Servidor", foreign_keys=[monitor_cpf], backref="rotas_como_monitor"
    )
    veiculo = db.relationship(
        "Veiculo", back_populates="rota", foreign_keys=[veiculo_placa]
    )

    alunos = db.relationship(
        "AlunoTransporte", backref="rota", lazy=True, cascade="all, delete-orphan"
    )


class TrechoRota(db.Model):
    """ Tabela de detalhes de quilometragem por trecho em uma rota. """
    __tablename__ = "trecho_rota"
    id = db.Column(db.Integer, primary_key=True)
    rota_id = db.Column(db.Integer, db.ForeignKey("rota_transporte.id"), nullable=False)
    turno = db.Column(db.String(10), nullable=False)  # 'manha' ou 'tarde'
    tipo_viagem = db.Column(db.String(10), nullable=False)  # 'ida' ou 'volta'
    distancia_km = db.Column(db.Float, nullable=False)
    descricao = db.Column(db.String(200), nullable=True)


class AlunoTransporte(db.Model):
    __tablename__ = "aluno_transporte"
    id = db.Column(db.Integer, primary_key=True)
    nome_completo = db.Column(db.String(200), nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    ano_estudo = db.Column(
        db.String(50), nullable=False
    )  # Ex: "5º Ano", "Ensino Médio 2º Ano"
    turno = db.Column(db.String(20), nullable=False)  # "Manhã" ou "Tarde"
    escola = db.Column(db.String(200), nullable=False)
    zona = db.Column(db.String(20), nullable=False)
    nome_responsavel = db.Column(db.String(200), nullable=False)
    telefone_responsavel = db.Column(db.String(20), nullable=False)
    endereco_aluno = db.Column(db.String(300), nullable=False)
    rota_id = db.Column(db.Integer, db.ForeignKey("rota_transporte.id"), nullable=False)
    sexo = db.Column(db.String(20), nullable=True)  # Ex: Masculino, Feminino
    cor = db.Column(db.String(50), nullable=True)  # Ex: Branca, Parda, Preta, etc.
    nivel_ensino = db.Column(db.String(100), nullable=True)
    possui_deficiencia = db.Column(db.Boolean, default=False)
    tipo_deficiencia = db.Column(
        db.String(200), nullable=True
    )  # Campo para descrever a deficiência


class Protocolo(db.Model):
    __tablename__ = "protocolo"
    id = db.Column(db.Integer, primary_key=True)
    numero_protocolo = db.Column(db.String(20), unique=True, nullable=False)
    ano = db.Column(db.Integer, nullable=True)
    assunto = db.Column(db.String(300), nullable=False)
    tipo_documento = db.Column(db.String(100), nullable=False)
    interessado = db.Column(db.String(200), nullable=False)
    setor_origem = db.Column(db.String(150), nullable=False)
    setor_atual = db.Column(db.String(150), nullable=False)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default="Aberto")
    motivo_cancelamento = db.Column(db.Text, nullable=True)
    
    # NOVOS CAMPOS SEI / GESTOR360
    prioridade = db.Column(db.String(20), default="Média") # Baixa, Média, Alta, Urgente
    prazo_dias = db.Column(db.Integer, default=5)
    data_limite = db.Column(db.DateTime, nullable=True)
    sigilo = db.Column(db.String(20), default="Público") # Público, Reservado, Confidencial
    descricao = db.Column(db.Text, nullable=True)
    tags = db.Column(db.String(255), nullable=True) # Ex: "MP, FNDE, Urgente"
    
    # DADOS DO SOLICITANTE
    solicitante_tipo = db.Column(db.String(20), default="Pessoa Física") # Pessoa Física, Pessoa Jurídica, Servidor
    solicitante_cpf_cnpj = db.Column(db.String(20), nullable=True)
    solicitante_nome = db.Column(db.String(200), nullable=True)
    solicitante_email = db.Column(db.String(120), nullable=True)
    solicitante_telefone = db.Column(db.String(50), nullable=True)
    solicitante_cargo = db.Column(db.String(100), nullable=True)
    solicitante_matricula = db.Column(db.String(50), nullable=True)
    
    # VALIDAÇÃO PÚBLICA / QR CODE
    codigo_validacao = db.Column(db.String(64), unique=True, nullable=True)
    qrcode_hash = db.Column(db.String(64), nullable=True)

    tramitacoes = db.relationship(
        "Tramitacao", backref="protocolo", lazy=True, cascade="all, delete-orphan"
    )
    anexos = db.relationship(
        "Anexo", backref="protocolo", lazy=True, cascade="all, delete-orphan"
    )
    logs_auditoria = db.relationship(
        "LogAuditoriaProtocolo", backref="protocolo", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def status_sla(self):
        if self.status in ['Finalizado', 'Concluído', 'Arquivado', 'Cancelado']:
            return 'Concluído'
        if not self.data_limite:
            return 'Dentro do Prazo'
        today = datetime.utcnow().date()
        limite = self.data_limite.date()
        if limite < today:
            return 'Atrasado'
        elif limite == today:
            return 'Vence Hoje'
        else:
            return 'Dentro do Prazo'


class Tramitacao(db.Model):
    __tablename__ = "tramitacao"
    id = db.Column(db.Integer, primary_key=True)
    protocolo_id = db.Column(db.Integer, db.ForeignKey("protocolo.id"), nullable=False)
    setor_origem = db.Column(db.String(150), nullable=False)
    setor_destino = db.Column(db.String(150), nullable=False)
    data_envio = db.Column(db.DateTime, default=datetime.utcnow)
    despacho = db.Column(db.Text, nullable=True)
    usuario_responsavel = db.Column(db.String(100))
    prazo_dias = db.Column(db.Integer, nullable=True)
    data_limite = db.Column(db.DateTime, nullable=True)
    status_prazo = db.Column(db.String(50), default="Dentro do Prazo")
    assinatura_digital_tipo = db.Column(db.String(50), default="Interna") # Interna, Gov.br, ICP-Brasil
    assinatura_hash = db.Column(db.String(255), nullable=True)


class Anexo(db.Model):
    __tablename__ = "anexo"
    id = db.Column(db.Integer, primary_key=True)
    protocolo_id = db.Column(db.Integer, db.ForeignKey("protocolo.id"), nullable=False)
    nome_arquivo = db.Column(db.String(255), nullable=False)
    nome_original = db.Column(db.String(255), nullable=False)
    tamanho_bytes = db.Column(db.Integer, nullable=True, default=0)
    extensao = db.Column(db.String(20), nullable=True)
    versao = db.Column(db.Integer, default=1)
    usuario_uploader = db.Column(db.String(100), nullable=True)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)


class TipoProtocolo(db.Model):
    __tablename__ = "tipo_protocolo"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), unique=True, nullable=False)
    descricao = db.Column(db.String(255), nullable=True)
    prazo_padrao_dias = db.Column(db.Integer, default=5)
    setor_padrao = db.Column(db.String(150), nullable=True)
    ativo = db.Column(db.Boolean, default=True)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)


class ModeloDocumento(db.Model):
    __tablename__ = "modelo_documento"
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(150), nullable=False)
    tipo_documento = db.Column(db.String(100), nullable=False)
    conteudo = db.Column(db.Text, nullable=False)
    ativo = db.Column(db.Boolean, default=True)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)


class LogAuditoriaProtocolo(db.Model):
    __tablename__ = "log_auditoria_protocolo"
    id = db.Column(db.Integer, primary_key=True)
    protocolo_id = db.Column(db.Integer, db.ForeignKey("protocolo.id"), nullable=False)
    usuario = db.Column(db.String(100), nullable=False)
    acao = db.Column(db.String(100), nullable=False) # Ex: Criou, Tramitou, Visualizou, Assinou, Imprimiu
    detalhes = db.Column(db.Text, nullable=True)
    ip = db.Column(db.String(50), nullable=True)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)


class NotificacaoProtocolo(db.Model):
    __tablename__ = "notificacao_protocolo"
    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(100), nullable=False)
    protocolo_id = db.Column(db.Integer, db.ForeignKey("protocolo.id"), nullable=False)
    mensagem = db.Column(db.String(255), nullable=False)
    lida = db.Column(db.Boolean, default=False)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)


class Contrato(db.Model):
    __tablename__ = "contrato"
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    servidor_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=False
    )
    conteudo = db.Column(db.Text, nullable=False)
    assinatura_secretaria_tipo = db.Column(db.String(20), default="manual")
    assinatura_secretaria_dados = db.Column(db.String(255), nullable=True)
    data_geracao = db.Column(db.DateTime, default=datetime.utcnow)

    # --- ALTERAÇÃO APLICADA AQUI ---
    # Remova o 'cascade' para que a exclusão não seja automática.
    servidor = db.relationship("Servidor", backref="contratos")


class LocalPatrimonio(db.Model):
    __tablename__ = "patrimonio_local"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)  # Ex: "SEMED - Sala da Coordenação"
    predio_unidade = db.Column(db.String(200), nullable=True)  # Ex: "Sede SEMED", "Escola Municipal X"
    sala_setor = db.Column(db.String(150), nullable=True)  # Ex: "Sala 02 / TI"
    endereco = db.Column(db.String(300), nullable=True)
    responsavel_setor = db.Column(db.String(200), nullable=True)
    secretaria_id = db.Column(db.Integer, db.ForeignKey("secretaria.id"), nullable=True)
    secretaria = db.relationship("Secretaria", backref="locais_patrimonio")
    ativo = db.Column(db.Boolean, default=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<LocalPatrimonio {self.nome}>'


class NotaFiscalPatrimonio(db.Model):
    __tablename__ = "patrimonio_nota_fiscal"
    id = db.Column(db.Integer, primary_key=True)
    numero_nf = db.Column(db.String(50), nullable=False)
    serie_nf = db.Column(db.String(20), nullable=True)
    chave_acesso = db.Column(db.String(60), nullable=True)
    data_emissao = db.Column(db.Date, nullable=True)
    data_recebimento = db.Column(db.Date, nullable=True)
    fornecedor_nome = db.Column(db.String(200), nullable=True)
    fornecedor_cnpj = db.Column(db.String(25), nullable=True)
    forma_aquisicao = db.Column(db.String(80), default="Compra / Licitação")
    numero_processo = db.Column(db.String(100), nullable=True)
    modalidade_licitacao = db.Column(db.String(100), nullable=True)
    numero_contrato = db.Column(db.String(80), nullable=True)
    numero_empenho = db.Column(db.String(80), nullable=True)
    fonte_recursos = db.Column(db.String(150), nullable=True)
    conta_contabil = db.Column(db.String(120), nullable=True)
    valor_total_nf = db.Column(db.Float, default=0.0)
    arquivo_nf_url = db.Column(db.String(500), nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    usuario_registro = db.Column(db.String(100), nullable=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    bens = db.relationship("Patrimonio", backref="nota_fiscal_rel", lazy=True)

    def __repr__(self):
        return f'<NotaFiscalPatrimonio NF {self.numero_nf} - {self.fornecedor_nome}>'


class Patrimonio(db.Model):
    __tablename__ = "patrimonio"

    # Campos de Identificação
    id = db.Column(db.Integer, primary_key=True)
    numero_patrimonio = db.Column(db.String(50), unique=True, nullable=True) # Também conhecido como Tombamento
    descricao = db.Column(db.String(300), nullable=False) # Nome principal do bem
    categoria = db.Column(db.String(100), nullable=True) # Ex: Móveis, Eletrônicos, Veículos
    
    # Controle de Estado e Uso (Essencial para o novo Design)
    status = db.Column(db.String(50), nullable=False, default="Ativo") # Ativo, Manutenção, Baixado
    estado_conservacao = db.Column(db.String(50), default="Bom") # Novo, Bom, Regular, Ruim, Inservível
    situacao_uso = db.Column(db.String(50), default="Em uso") # Em uso, Almoxarifado, Manutenção, Cedido
    
    # Detalhes Técnicos
    marca = db.Column(db.String(100))
    modelo = db.Column(db.String(100))
    numero_serie = db.Column(db.String(120), nullable=True)
    especificacao_tecnica = db.Column(db.Text, nullable=True)
    localizacao = db.Column(db.String(200), nullable=False) # Ex: "SEMED - Sala 01"
    local_id = db.Column(db.Integer, db.ForeignKey("patrimonio_local.id"), nullable=True)
    local_rel = db.relationship("LocalPatrimonio", backref="patrimonios_alocados")
    
    # Dados Financeiros, Contábeis e de Nota Fiscal (Controle Interno / MCASP)
    nota_fiscal_id = db.Column(db.Integer, db.ForeignKey("patrimonio_nota_fiscal.id"), nullable=True)
    forma_aquisicao = db.Column(db.String(80), default="Compra / Licitação")
    numero_nota_fiscal = db.Column(db.String(50), nullable=True)
    serie_nota_fiscal = db.Column(db.String(20), nullable=True)
    chave_nfe = db.Column(db.String(60), nullable=True)
    data_nota_fiscal = db.Column(db.Date, nullable=True)
    fornecedor_nome = db.Column(db.String(200), nullable=True)
    fornecedor_cnpj = db.Column(db.String(25), nullable=True)
    numero_empenho = db.Column(db.String(80), nullable=True)
    numero_processo = db.Column(db.String(100), nullable=True)
    modalidade_licitacao = db.Column(db.String(100), nullable=True)
    numero_contrato = db.Column(db.String(80), nullable=True)
    fonte_recursos = db.Column(db.String(150), nullable=True)
    conta_contabil = db.Column(db.String(120), nullable=True)
    vida_util_anos = db.Column(db.Integer, nullable=True, default=5)
    valor_residual = db.Column(db.Float, nullable=True, default=0.0)
    garantia_ate = db.Column(db.Date, nullable=True)
    data_atesto = db.Column(db.Date, nullable=True)

    data_aquisicao = db.Column(db.Date, nullable=True)
    valor_aquisicao = db.Column(db.Float, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    foto_url = db.Column(db.String(500)) # Link para a imagem no Supabase Storage
    arquivo_nf_url = db.Column(db.String(500), nullable=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    # Responsável pelo Bem (Campo de texto livre + retrocompatibilidade com Servidor)
    responsavel_nome = db.Column(db.String(200), nullable=True)
    responsavel_cargo = db.Column(db.String(120), nullable=True)
    responsavel_matricula = db.Column(db.String(60), nullable=True)

    servidor_responsavel_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=True
    )
    responsavel = db.relationship(
        "Servidor", backref=db.backref("patrimonios_responsaveis", lazy=True)
    )

    # ---> Vínculo com a Secretaria <---
    secretaria_id = db.Column(db.Integer, db.ForeignKey("secretaria.id"), nullable=True)
    secretaria = db.relationship("Secretaria", backref="patrimonios")

    # Histórico de movimentações
    movimentacoes = db.relationship(
        "MovimentacaoPatrimonio",
        backref="patrimonio",
        lazy=True,
        cascade="all, delete-orphan",
    )

    @property
    def nome_responsavel_atual(self):
        if self.responsavel_nome and self.responsavel_nome.strip():
            return self.responsavel_nome.strip()
        if self.responsavel:
            return self.responsavel.nome
        return None

    @property
    def ja_transferido(self):
        return bool(self.movimentacoes and len(self.movimentacoes) > 0)

    @property
    def qtd_transferencias(self):
        return len(self.movimentacoes) if self.movimentacoes else 0

    def __repr__(self):
        return f'<Patrimonio {self.numero_patrimonio} - {self.descricao}>'


class MovimentacaoPatrimonio(db.Model):
    __tablename__ = "movimentacao_patrimonio"
    id = db.Column(db.Integer, primary_key=True)
    patrimonio_id = db.Column(
        db.Integer, db.ForeignKey("patrimonio.id"), nullable=False
    )
    data_movimentacao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # De onde veio
    local_origem = db.Column(db.String(200), nullable=False)
    responsavel_anterior_nome = db.Column(db.String(200), nullable=True)
    responsavel_anterior_cargo = db.Column(db.String(120), nullable=True)
    responsavel_anterior_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=True
    )

    # Para onde foi
    local_destino = db.Column(db.String(200), nullable=False)
    responsavel_novo_nome = db.Column(db.String(200), nullable=True)
    responsavel_novo_cpf_doc = db.Column(db.String(30), nullable=True)
    responsavel_novo_cargo = db.Column(db.String(120), nullable=True)
    responsavel_novo_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=True
    )

    motivo_transferencia = db.Column(db.Text, nullable=True)

    # Quem registrou a movimentação
    usuario_registro = db.Column(db.String(80), nullable=False)

    responsavel_anterior = db.relationship(
        "Servidor", foreign_keys=[responsavel_anterior_cpf]
    )
    responsavel_novo = db.relationship("Servidor", foreign_keys=[responsavel_novo_cpf])

    @property
    def nome_origem_exibicao(self):
        if self.responsavel_anterior_nome and self.responsavel_anterior_nome.strip():
            return self.responsavel_anterior_nome.strip()
        if self.responsavel_anterior:
            return self.responsavel_anterior.nome
        return "N/A"

    @property
    def nome_destino_exibicao(self):
        if self.responsavel_novo_nome and self.responsavel_novo_nome.strip():
            return self.responsavel_novo_nome.strip()
        if self.responsavel_novo:
            return self.responsavel_novo.nome
        return "N/A"

    @property
    def cpf_destino_exibicao(self):
        if self.responsavel_novo_cpf_doc and self.responsavel_novo_cpf_doc.strip():
            return self.responsavel_novo_cpf_doc.strip()
        if self.responsavel_novo_cpf and self.responsavel_novo_cpf.strip():
            return self.responsavel_novo_cpf.strip()
        if self.responsavel_novo and self.responsavel_novo.cpf:
            return self.responsavel_novo.cpf
        return None

    @property
    def cargo_destino_exibicao(self):
        if self.responsavel_novo_cargo and self.responsavel_novo_cargo.strip():
            return self.responsavel_novo_cargo.strip()
        if self.responsavel_novo and self.responsavel_novo.funcao:
            return self.responsavel_novo.funcao
        return None


class Escola(db.Model):
    __tablename__ = "escola"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False, unique=True)
    codigo_inep = db.Column(db.String(20), unique=True, nullable=True, index=True)
    endereco = db.Column(db.String(300))
    telefone = db.Column(db.String(20))
    
    zona = db.Column(db.String(20)) 

    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)

    diretor_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"))
    responsavel_merenda_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"))
    
    # --- NOVOS CAMPOS PARA COMPATIBILIDADE ---
    diretor_responsavel = db.Column(db.String(200)) # Nome em texto para o cadastro rápido
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=True) # Essencial para o Gestor 360
    # -----------------------------------------

    status = db.Column(
        db.String(20), nullable=False, default="Ativa"
    )  # Ativa / Inativa

    diretor = db.relationship("Servidor", foreign_keys=[diretor_cpf])
    responsavel_merenda = db.relationship(
        "Servidor", foreign_keys=[responsavel_merenda_cpf]
    )
    # Relação com a secretaria
    secretaria = db.relationship('Secretaria', backref='escolas_vinculadas')

class ProdutoMerenda(db.Model):
    __tablename__ = 'produto_merenda'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    categoria = db.Column(db.String(50)) # Merenda ou Agricultura Familiar
    unidade_medida = db.Column(db.String(20)) # Ex: FRD, CX (Compra)
    unidade_consumo = db.Column(db.String(20)) # Ex: KG, UNID (Saída/Escola)
    fator_conversao = db.Column(db.Float, default=1.0)
    estoque_atual = db.Column(db.Float, default=0.0)
    
    # --- NOVOS CAMPOS PROFISSIONAIS ---
    estoque_minimo = db.Column(db.Float, default=10.0) # Para alertas
    tipo_armazenamento = db.Column(db.String(50)) # Ex: Seco, Refrigerado, Congelado
    perecivel = db.Column(db.Boolean, default=True)
    
    # Dados Nutricionais (Baseado em 100g ou 100ml) - Essencial para o PNAE
    calorias = db.Column(db.Float, default=0.0)
    proteinas = db.Column(db.Float, default=0.0)
    carboidratos = db.Column(db.Float, default=0.0)
    lipidios = db.Column(db.Float, default=0.0) # Gorduras
    
    # Relacionamentos
    
class EstoqueMovimento(db.Model):
    __tablename__ = "estoque_movimento"
    id = db.Column(db.Integer, primary_key=True)
    produto_id = db.Column(
        db.Integer, db.ForeignKey("produto_merenda.id"), nullable=False
    )
    tipo = db.Column(db.String(50), nullable=False)  # 'Entrada', 'Saída Escola', 'Estorno Escola', 'Perda/Avaria', 'Ajuste Saldo'
    quantidade = db.Column(db.Float, nullable=False) # Quantidade convertida em Unidade Base (Consumo)

    # Dados da Embalagem / Conversão (Auditoria)
    unidade_movimento = db.Column(db.String(20))     # Ex: 'CX', 'FRD', 'UNID', 'KG'
    quantidade_embalagem = db.Column(db.Float)       # Ex: 5 (Caixas)
    fator_utilizado = db.Column(db.Float, default=1.0) # Ex: 24 (unidades por caixa)

    data_movimento = db.Column(db.DateTime, default=datetime.utcnow)

    # Para Entradas
    fornecedor = db.Column(db.String(200))
    lote = db.Column(db.String(50))
    data_validade = db.Column(db.Date)

    # Para Saídas, Distribuição e Estornos de Escola
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), nullable=True)
    solicitacao_id = db.Column(db.Integer, db.ForeignKey("solicitacao_merenda.id"), nullable=True)
    movimento_origem_id = db.Column(db.Integer, db.ForeignKey("estoque_movimento.id"), nullable=True, index=True)
    motivo_estorno = db.Column(db.String(150), nullable=True)
    responsavel_escola = db.Column(db.String(150), nullable=True)
    observacao = db.Column(db.Text)

    # Rastreabilidade
    usuario_responsavel = db.Column(db.String(80), nullable=False)
    codigo_grupo = db.Column(db.String(50), nullable=True, index=True)

    produto = db.relationship("ProdutoMerenda", backref="movimentos")
    escola = db.relationship("Escola")
    solicitacao = db.relationship("SolicitacaoMerenda")
    movimento_origem = db.relationship("EstoqueMovimento", remote_side=[id], backref="estornos_vinculados")


class SolicitacaoMerenda(db.Model):
    __tablename__ = "solicitacao_merenda"
    id = db.Column(db.Integer, primary_key=True)
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), nullable=False)
    data_solicitacao = db.Column(db.DateTime, default=datetime.utcnow)
    data_entrega = db.Column(db.DateTime)
    status = db.Column(
        db.String(50), default="Pendente"
    )  # Pendente, Autorizada, Entregue, Cancelada

    # Rastreabilidade completa
    solicitante_cpf = db.Column(
        db.String(14), db.ForeignKey("servidor.cpf"), nullable=False
    )
    autorizador_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"))
    entregador_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"))

    escola = db.relationship("Escola", backref="solicitacoes")
    itens = db.relationship(
        "SolicitacaoItem", backref="solicitacao", cascade="all, delete-orphan"
    )

    solicitante = db.relationship("Servidor", foreign_keys=[solicitante_cpf])
    autorizador = db.relationship("Servidor", foreign_keys=[autorizador_cpf])
    entregador = db.relationship("Servidor", foreign_keys=[entregador_cpf])


class SolicitacaoItem(db.Model):
    __tablename__ = "solicitacao_item"
    id = db.Column(db.Integer, primary_key=True)
    solicitacao_merenda_id = db.Column(
        db.Integer, db.ForeignKey("solicitacao_merenda.id"), nullable=False
    )
    produto_id = db.Column(
        db.Integer, db.ForeignKey("produto_merenda.id"), nullable=False
    )
    quantidade_solicitada = db.Column(db.Float, nullable=False)

    produto = db.relationship("ProdutoMerenda")


class Cardapio(db.Model):
    __tablename__ = "cardapio"
    
    id = db.Column(db.Integer, primary_key=True)
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), nullable=False)
    mes = db.Column(db.Integer, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    observacoes = db.Column(db.Text)
    
    # --- NOVOS CAMPOS PNAE ---
    nome = db.Column(db.String(150), nullable=True)
    etapa_pnae = db.Column(db.String(80), nullable=True)
    modalidade_atendimento = db.Column(db.String(80), nullable=True)
    validade_inicio = db.Column(db.Date, nullable=True)
    validade_fim = db.Column(db.Date, nullable=True)
    
    # NOVO CAMPO: Identificação da Semana (Ex: "1ª e 3ª Semana")
    semanas_referencia = db.Column(db.String(100), nullable=True)

    restricao_alergica = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default="Ativo")

    # Relacionamentos
    escola = db.relationship("Escola", backref="cardapios")
    pratos = db.relationship("PratoDiario", backref="cardapio", cascade="all, delete-orphan")
    historico = db.relationship("HistoricoCardapio", backref="cardapio", cascade="all, delete-orphan")
    itens_pnae = db.relationship("CardapioItemDiario", backref="cardapio", cascade="all, delete-orphan", order_by="CardapioItemDiario.id")
    
    # NOVO RELACIONAMENTO PARA MÚLTIPLOS NUTRICIONISTAS
    nutricionistas = db.relationship("CardapioNutricionista", backref="cardapio", cascade="all, delete-orphan")


# ADICIONE ESTA NOVA CLASSE NO SEU ARQUIVO MODELS.PY
class CardapioNutricionista(db.Model):
    __tablename__ = "cardapio_nutricionista"
    
    id = db.Column(db.Integer, primary_key=True)
    cardapio_id = db.Column(db.Integer, db.ForeignKey("cardapio.id", ondelete="CASCADE"), nullable=False)
    nome = db.Column(db.String(120), nullable=False)
    crn = db.Column(db.String(40), nullable=False)

class CardapioItemDiario(db.Model):
    __tablename__ = "cardapio_item_diario"

    id = db.Column(db.Integer, primary_key=True)
    cardapio_id = db.Column(db.Integer, db.ForeignKey("cardapio.id", ondelete="CASCADE"), nullable=False)
    dia_semana = db.Column(db.String(20), nullable=False)      # Segunda-feira, Terça-feira...
    tipo_refeicao = db.Column(db.String(50), nullable=False)    # Desjejum, Almoço, Lanche...
    horario_servido = db.Column(db.String(10), nullable=True)
    descricao_preparacao = db.Column(db.Text, nullable=False)
    bebida_acompanhamento = db.Column(db.String(150), nullable=True)
    informacao_nutricional_resumo = db.Column(db.String(255), nullable=True)
    
class PratoDiario(db.Model):
    __tablename__ = "prato_diario"
    id = db.Column(db.Integer, primary_key=True)
    cardapio_id = db.Column(db.Integer, db.ForeignKey("cardapio.id"), nullable=False)
    # --- ALTERAÇÃO APLICADA AQUI ---
    data_prato = db.Column(db.Date, nullable=False)  # Armazena a data exata do prato
    nome_prato = db.Column(db.String(200), nullable=False)


class HistoricoCardapio(db.Model):
    __tablename__ = "historico_cardapio"
    id = db.Column(db.Integer, primary_key=True)
    cardapio_id = db.Column(db.Integer, db.ForeignKey("cardapio.id"), nullable=False)
    usuario = db.Column(db.String(80), nullable=False)
    data_modificacao = db.Column(db.DateTime, default=datetime.utcnow)
    descricao_mudanca = db.Column(
        db.Text, nullable=False
    )  # Ex: "Alterou o prato de Terça-feira de 'Macarronada' para 'Arroz com Frango'."


# models.py

# ... (todos os seus outros modelos) ...


class Motorista(db.Model):
    __tablename__ = "motorista"  # Renomeia a tabela no banco de dados
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)

    # NOVOS CAMPOS ADICIONADOS
    tipo_vinculo = db.Column(db.String(50))  # Efetivo, Contratado, Terceirizado
    secretaria = db.Column(db.String(150))  # Secretaria a que pertence

    rg = db.Column(db.String(20))
    cpf = db.Column(db.String(14), unique=True)
    endereco = db.Column(db.String(250))
    telefone = db.Column(db.String(20))
    cnh_numero = db.Column(db.String(20))
    cnh_categoria = db.Column(db.String(5))
    cnh_validade = db.Column(db.Date)
    rota_descricao = db.Column(db.String(300))
    turno = db.Column(db.String(50))
    veiculo_modelo = db.Column(db.String(100))
    veiculo_ano = db.Column(db.Integer)
    veiculo_placa = db.Column(db.String(10))
    documentos = db.relationship(
        "DocumentoMotorista",
        backref="motorista",
        lazy=True,
        cascade="all, delete-orphan",
    )


class DocumentoMotorista(db.Model):
    __tablename__ = "documento_motorista"  # Renomeia a tabela no banco de dados
    id = db.Column(db.Integer, primary_key=True)
    motorista_id = db.Column(db.Integer, db.ForeignKey("motorista.id"), nullable=False)
    tipo_documento = db.Column(db.String(100), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    upload_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)


class GAM(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    servidor_num_contrato = db.Column(db.String(50), db.ForeignKey("servidor.num_contrato"), nullable=False)
    servidor = db.relationship("Servidor", backref="gams", foreign_keys=[servidor_num_contrato])

    # --- CAMPOS DETALHADOS DO FORMULÁRIO ---
    # Seção "Observações da Chefia"
    texto_inicial_observacoes = db.Column(db.Text, nullable=True) # "A requerente é efetiva..."

    # Seção do Laudo Médico
    data_laudo = db.Column(db.Date, nullable=True) # "datada do dia..."
    medico_laudo = db.Column(db.String(200), nullable=True) # "o médico psiquiatra..."
    dias_afastamento_laudo = db.Column(db.Integer, nullable=True) # "recomenda 90 dias..."
    justificativa_laudo = db.Column(db.Text, nullable=True) # "pois declara que a servidora..."

    # Seção do CID e Encaminhamento
    cid10 = db.Column(db.String(20), nullable=True)
    
    data_emissao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=False, default="Emitida")
    
    
    
    
class Secretaria(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), unique=True, nullable=False)

    def __repr__(self):
        return f'<Secretaria {self.nome}>'    

		
# ==========================================================
# MÓDULO DE ALMOXARIFADO (GESTÃO PÚBLICA MUNICIPAL - SEME)
# ==========================================================

class AlmoxCategoria(db.Model):
    __tablename__ = 'almox_categoria'
    id = db.Column(db.Integer, primary_key=True)
    codigo_subelemento = db.Column(db.String(30), nullable=True, index=True)  # Ex: 3.3.90.30.16
    conta_contabil = db.Column(db.String(50), nullable=True)  # Ex: 1.1.5.6.1.01.00
    nome = db.Column(db.String(150), nullable=False, unique=True)
    descricao = db.Column(db.String(300), nullable=True)
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    materiais = db.relationship('Material', back_populates='categoria_rel', lazy=True)

    def __repr__(self):
        return f'<AlmoxCategoria {self.codigo_subelemento or ""} - {self.nome}>'


class AlmoxSetor(db.Model):
    """Setores internos da Secretaria Municipal de Educação (SEME)."""
    __tablename__ = 'almox_setor'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(30), unique=True, nullable=True)  # Ex: SEME-PED
    nome = db.Column(db.String(180), nullable=False, unique=True)
    sigla = db.Column(db.String(30), nullable=True)
    responsavel_nome = db.Column(db.String(200), nullable=True)
    responsavel_cpf = db.Column(db.String(14), db.ForeignKey('servidor.cpf'), nullable=True)
    telefone = db.Column(db.String(30), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=True)
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    secretaria = db.relationship('Secretaria', backref='setores_almoxarifado')
    responsavel_servidor = db.relationship('Servidor', foreign_keys=[responsavel_cpf])

    def __repr__(self):
        return f'<AlmoxSetor {self.nome}>'


class Fornecedor(db.Model):
    __tablename__ = 'almox_fornecedor'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    razao_social = db.Column(db.String(220), nullable=True)
    cnpj = db.Column(db.String(20), unique=True, nullable=True)
    inscricao_estadual = db.Column(db.String(40), nullable=True)
    endereco = db.Column(db.String(300))
    telefone = db.Column(db.String(30))
    email = db.Column(db.String(120))
    contato_nome = db.Column(db.String(150), nullable=True)
    dados_bancarios = db.Column(db.Text)
    ativo = db.Column(db.Boolean, default=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    materiais = db.relationship('Material', back_populates='fornecedor_padrao')
    movimentacoes = db.relationship('MovimentoEstoque', back_populates='fornecedor')
    entradas = db.relationship('AlmoxEntrada', back_populates='fornecedor', lazy=True)


class Material(db.Model):
    __tablename__ = 'almox_material'
    id = db.Column(db.Integer, primary_key=True)
    codigo_interno = db.Column(db.String(50), unique=True, nullable=True)
    codigo_catmat = db.Column(db.String(40), nullable=True)
    descricao = db.Column(db.String(300), nullable=False)
    especificacao_tecnica = db.Column(db.Text, nullable=True)
    marca_referencia = db.Column(db.String(100), nullable=True)
    unidade_medida = db.Column(db.String(20), nullable=False)  # Unidade base de consumo/saída (UN, RESMA, PCT, L)
    unidade_compra = db.Column(db.String(20), nullable=True)   # Unidade de entrada opcional (CX, FRD)
    fator_conversao = db.Column(db.Float, default=1.0)         # Quantas unidades base existem em 1 unidade de compra
    categoria = db.Column(db.String(100))                      # Retrocompatibilidade texto
    categoria_id = db.Column(db.Integer, db.ForeignKey('almox_categoria.id'), nullable=True)
    estoque_atual = db.Column(db.Float, nullable=False, default=0.0)
    estoque_minimo = db.Column(db.Float, default=0.0)
    ponto_pedido = db.Column(db.Float, default=0.0)
    estoque_maximo = db.Column(db.Float, default=0.0)
    localizacao_fisica = db.Column(db.String(100))
    ultimo_custo = db.Column(db.Float, default=0.0)
    custo_medio = db.Column(db.Float, default=0.0)             # Custo Médio Ponderado Móvel (NBC TSP 04)
    codigo_barras = db.Column(db.String(100), unique=True, nullable=True)
    controla_validade = db.Column(db.Boolean, default=False)
    controla_lote = db.Column(db.Boolean, default=False)
    ativo = db.Column(db.Boolean, default=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    fornecedor_padrao_id = db.Column(db.Integer, db.ForeignKey('almox_fornecedor.id'), nullable=True)
    fornecedor_padrao = db.relationship('Fornecedor', back_populates='materiais')
    categoria_rel = db.relationship('AlmoxCategoria', back_populates='materiais')

    movimentacoes = db.relationship('MovimentoEstoque', backref='material', lazy=True)
    lotes = db.relationship('AlmoxLote', back_populates='material', lazy=True)

    @property
    def custo_referencia(self):
        """Retorna o Custo Médio Ponderado (CMPM) vigente ou fallback para ultimo_custo."""
        if self.custo_medio and self.custo_medio > 0:
            return float(self.custo_medio)
        return float(self.ultimo_custo or 0.0)

    @property
    def valor_estoque_atual(self):
        return round(float(self.estoque_atual or 0.0) * self.custo_referencia, 2)

    @property
    def nome_categoria_exibicao(self):
        if self.categoria_rel:
            return self.categoria_rel.nome
        return self.categoria or 'Sem Categoria'

    @property
    def codigo_subelemento_exibicao(self):
        if self.categoria_rel and self.categoria_rel.codigo_subelemento:
            return self.categoria_rel.codigo_subelemento
        return '3.3.90.30.99'


class AlmoxEntrada(db.Model):
    """Documento de Entrada / Recebimento de Materiais no Almoxarifado (NF-e / Empenho / Doação)."""
    __tablename__ = 'almox_entrada'
    id = db.Column(db.Integer, primary_key=True)
    numero_entrada = db.Column(db.String(40), unique=True, nullable=False, index=True)
    tipo_entrada = db.Column(db.String(80), nullable=False, default='Compra / Licitação')
    # Dados Fiscais
    numero_nf = db.Column(db.String(60), nullable=True, index=True)
    serie_nf = db.Column(db.String(20), nullable=True)
    chave_nfe = db.Column(db.String(60), nullable=True)
    data_emissao_nf = db.Column(db.Date, nullable=True)
    data_recebimento = db.Column(db.Date, nullable=False, default=date.today, index=True)
    # Dados Orçamentários e Contratuais
    fornecedor_id = db.Column(db.Integer, db.ForeignKey('almox_fornecedor.id'), nullable=True)
    fornecedor_nome_snapshot = db.Column(db.String(220), nullable=True)
    contrato_fiscal_id = db.Column(db.Integer, db.ForeignKey('fiscal_contrato.id'), nullable=True)
    numero_empenho = db.Column(db.String(80), nullable=True, index=True)
    numero_processo = db.Column(db.String(100), nullable=True)
    modalidade_licitacao = db.Column(db.String(100), nullable=True)
    numero_contrato_arp = db.Column(db.String(80), nullable=True)
    fonte_recursos = db.Column(db.String(120), nullable=True)  # MDE 25%, FUNDEB, QSE, PDDE, Recursos Próprios
    # Valores, Anexos e Auditoria
    valor_total = db.Column(db.Float, default=0.0)
    arquivo_nf_url = db.Column(db.String(500), nullable=True)  # URL no Supabase Storage
    observacoes = db.Column(db.Text, nullable=True)
    conferido_por_nome = db.Column(db.String(150), nullable=True)
    status = db.Column(db.String(30), nullable=False, default='Confirmada')  # Confirmada, Estornada
    motivo_estorno = db.Column(db.Text, nullable=True)
    data_estorno = db.Column(db.DateTime, nullable=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    fornecedor = db.relationship('Fornecedor', back_populates='entradas')
    contrato_fiscal = db.relationship('FiscalContrato', foreign_keys=[contrato_fiscal_id])
    usuario = db.relationship('User', foreign_keys=[usuario_id])
    itens = db.relationship('AlmoxEntradaItem', backref='entrada', lazy=True, cascade='all, delete-orphan')


class AlmoxEntradaItem(db.Model):
    __tablename__ = 'almox_entrada_item'
    id = db.Column(db.Integer, primary_key=True)
    entrada_id = db.Column(db.Integer, db.ForeignKey('almox_entrada.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False)
    quantidade_embalagem = db.Column(db.Float, nullable=False)
    unidade_entrada = db.Column(db.String(20), nullable=True)
    fator_conversao = db.Column(db.Float, default=1.0)
    quantidade_base = db.Column(db.Float, nullable=False)
    valor_unitario_base = db.Column(db.Float, default=0.0)
    valor_total = db.Column(db.Float, default=0.0)
    lote = db.Column(db.String(60), nullable=True)
    data_fabricacao = db.Column(db.Date, nullable=True)
    data_validade = db.Column(db.Date, nullable=True)

    material = db.relationship('Material')


class AlmoxLote(db.Model):
    """Controle de saldos por lote e validade (FEFO)."""
    __tablename__ = 'almox_lote'
    id = db.Column(db.Integer, primary_key=True)
    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False, index=True)
    entrada_item_id = db.Column(db.Integer, db.ForeignKey('almox_entrada_item.id'), nullable=True)
    numero_lote = db.Column(db.String(60), nullable=False)
    data_fabricacao = db.Column(db.Date, nullable=True)
    data_validade = db.Column(db.Date, nullable=True, index=True)
    quantidade_inicial = db.Column(db.Float, nullable=False, default=0.0)
    quantidade_atual = db.Column(db.Float, nullable=False, default=0.0)
    custo_unitario = db.Column(db.Float, default=0.0)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    material = db.relationship('Material', back_populates='lotes')
    entrada_item = db.relationship('AlmoxEntradaItem', foreign_keys=[entrada_item_id])


class Requisicao(db.Model):
    __tablename__ = 'almox_requisicao'
    id = db.Column(db.Integer, primary_key=True)
    numero_requisicao = db.Column(db.String(40), unique=True, nullable=True, index=True)
    data_solicitacao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(50), nullable=False, default='Pendente')
    # Pendente, Aprovada, Em Separação, Atendida Parcialmente, Atendida, Recusada, Cancelada
    prioridade = db.Column(db.String(20), default='Normal')  # Normal, Urgente
    justificativa = db.Column(db.Text)

    # Destino (Escola ou Setor da SEME)
    tipo_destino = db.Column(db.String(30), default='Setor SEME')  # Escola, Setor SEME, Outro
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True, index=True)
    setor_id = db.Column(db.Integer, db.ForeignKey('almox_setor.id'), nullable=True, index=True)
    destino_outro_descricao = db.Column(db.String(200), nullable=True)
    solicitante_nome_unidade = db.Column(db.String(180), nullable=True)  # Ex: Nome do Diretor ou Coordenador solicitante

    # Aprovação e Auditoria
    aprovador_usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    data_aprovacao = db.Column(db.DateTime, nullable=True)
    parecer_aprovacao = db.Column(db.Text, nullable=True)
    observacoes_almoxarifado = db.Column(db.Text, nullable=True)

    secretaria_solicitante_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=True)
    secretaria_solicitante = db.relationship('Secretaria', backref='requisicoes_almoxarifado')

    usuario_solicitante_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    usuario_solicitante = db.relationship('User', foreign_keys=[usuario_solicitante_id], backref='requisicoes_almoxarifado')
    aprovador_usuario = db.relationship('User', foreign_keys=[aprovador_usuario_id])

    escola = db.relationship('Escola', foreign_keys=[escola_id])
    setor = db.relationship('AlmoxSetor', foreign_keys=[setor_id])

    itens = db.relationship('RequisicaoItem', backref='requisicao', lazy='dynamic', cascade="all, delete-orphan")
    entregas = db.relationship('AlmoxEntrega', back_populates='requisicao', lazy=True)

    @property
    def nome_destino_exibicao(self):
        if self.tipo_destino == 'Escola' and self.escola:
            return self.escola.nome
        if self.tipo_destino == 'Setor SEME' and self.setor:
            return self.setor.nome
        if self.destino_outro_descricao:
            return self.destino_outro_descricao
        if self.secretaria_solicitante:
            return self.secretaria_solicitante.nome
        return 'SEME (Não especificado)'

    @property
    def codigo_exibicao(self):
        return self.numero_requisicao or f"REQ-{self.id:04d}"


class RequisicaoItem(db.Model):
    __tablename__ = 'almox_requisicao_item'
    id = db.Column(db.Integer, primary_key=True)
    quantidade_solicitada = db.Column(db.Float, nullable=False)
    quantidade_atendida = db.Column(db.Float, default=0.0)

    requisicao_id = db.Column(db.Integer, db.ForeignKey('almox_requisicao.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False)
    material = db.relationship('Material')

    @property
    def saldo_pendente(self):
        return max(0.0, float(self.quantidade_solicitada or 0.0) - float(self.quantidade_atendida or 0.0))


class AlmoxEntrega(db.Model):
    """Guia de Entrega / Saída de Materiais (Requisição, Entrega Direta, Distribuição em Lote, Baixa ou Devolução)."""
    __tablename__ = 'almox_entrega'
    id = db.Column(db.Integer, primary_key=True)
    codigo_guia = db.Column(db.String(40), unique=True, nullable=False, index=True)  # Ex: GUIA-2026-0001
    codigo_autenticacao = db.Column(db.String(40), nullable=True)
    tipo_saida = db.Column(db.String(60), nullable=False, default='Entrega Direta')
    # Requisição, Entrega Direta, Distribuição em Lote, Baixa Técnica, Devolução de Unidade

    requisicao_id = db.Column(db.Integer, db.ForeignKey('almox_requisicao.id'), nullable=True)
    lote_distribuicao_codigo = db.Column(db.String(40), nullable=True, index=True)  # Agrupa guias de uma distribuição em lote

    # Destino / Origem (em caso de devolução)
    tipo_destino = db.Column(db.String(30), nullable=False, default='Escola')  # Escola, Setor SEME, Outro, Baixa Interna
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True, index=True)
    setor_id = db.Column(db.Integer, db.ForeignKey('almox_setor.id'), nullable=True, index=True)
    destino_nome_snapshot = db.Column(db.String(220), nullable=True)

    # Datas e Responsáveis
    data_emissao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    data_entrega = db.Column(db.Date, nullable=False, default=date.today, index=True)
    entregador_nome = db.Column(db.String(160), nullable=True)
    recebedor_nome = db.Column(db.String(180), nullable=True)
    recebedor_cpf = db.Column(db.String(25), nullable=True)
    recebedor_cargo = db.Column(db.String(120), nullable=True)
    recebedor_servidor_cpf = db.Column(db.String(14), db.ForeignKey('servidor.cpf'), nullable=True)
    data_confirmacao_recebimento = db.Column(db.DateTime, nullable=True)

    # Financeiro, Documentos e Status
    valor_total = db.Column(db.Float, default=0.0)
    numero_processo_baixa = db.Column(db.String(100), nullable=True)
    comprovante_assinado_url = db.Column(db.String(500), nullable=True)  # URL no Supabase Storage
    justificativa = db.Column(db.Text, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(40), nullable=False, default='Entregue', index=True)
    # Em Separação, Em Trânsito, Entregue, Estornada
    motivo_estorno = db.Column(db.Text, nullable=True)
    data_estorno = db.Column(db.DateTime, nullable=True)
    usuario_emissor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)

    requisicao = db.relationship('Requisicao', back_populates='entregas')
    escola = db.relationship('Escola', foreign_keys=[escola_id])
    setor = db.relationship('AlmoxSetor', foreign_keys=[setor_id])
    recebedor_servidor = db.relationship('Servidor', foreign_keys=[recebedor_servidor_cpf])
    usuario_emissor = db.relationship('User', foreign_keys=[usuario_emissor_id])
    itens = db.relationship('AlmoxEntregaItem', backref='entrega', lazy=True, cascade='all, delete-orphan')

    @property
    def nome_destino_exibicao(self):
        if self.escola:
            return self.escola.nome
        if self.setor:
            return self.setor.nome
        return self.destino_nome_snapshot or 'Baixa / Uso Interno'


class AlmoxEntregaItem(db.Model):
    __tablename__ = 'almox_entrega_item'
    id = db.Column(db.Integer, primary_key=True)
    entrega_id = db.Column(db.Integer, db.ForeignKey('almox_entrega.id'), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False)
    requisicao_item_id = db.Column(db.Integer, db.ForeignKey('almox_requisicao_item.id'), nullable=True)
    lote_id = db.Column(db.Integer, db.ForeignKey('almox_lote.id'), nullable=True)
    quantidade = db.Column(db.Float, nullable=False)
    custo_unitario_medio = db.Column(db.Float, default=0.0)
    valor_total = db.Column(db.Float, default=0.0)
    observacao = db.Column(db.String(250), nullable=True)

    material = db.relationship('Material')
    requisicao_item = db.relationship('RequisicaoItem')
    lote = db.relationship('AlmoxLote')


class AlmoxInventario(db.Model):
    """Inventário Formal de Almoxarifado (Conformidade NBC TSP 04 / Controle Interno / TCE)."""
    __tablename__ = 'almox_inventario'
    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(40), unique=True, nullable=False, index=True)  # Ex: INV-2026-001
    exercicio = db.Column(db.Integer, nullable=False, default=lambda: date.today().year)
    tipo = db.Column(db.String(60), nullable=False, default='Geral Anual')
    # Geral Anual, Periódico / Mensal, Rotativo por Categoria, Extraordinário
    categoria_id = db.Column(db.Integer, db.ForeignKey('almox_categoria.id'), nullable=True)

    # Comissão de Inventário
    portaria_comissao = db.Column(db.String(150), nullable=True)
    presidente_comissao = db.Column(db.String(180), nullable=True)
    membros_comissao = db.Column(db.Text, nullable=True)  # Um membro por linha ou separados por vírgula

    # Configurações
    contagem_cega = db.Column(db.Boolean, default=True)
    bloquear_movimentacoes = db.Column(db.Boolean, default=False)

    # Ciclo de vida e Totais
    data_abertura = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    data_fechamento = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(40), nullable=False, default='Aberto')
    # Aberto, Em Conferência, Finalizado, Cancelado
    justificativa_geral = db.Column(db.Text, nullable=True)
    observacoes_conclusao = db.Column(db.Text, nullable=True)

    total_itens_contados = db.Column(db.Integer, default=0)
    total_divergencias = db.Column(db.Integer, default=0)
    valor_estoque_sistema = db.Column(db.Float, default=0.0)
    valor_estoque_fisico = db.Column(db.Float, default=0.0)
    valor_diferenca_liquida = db.Column(db.Float, default=0.0)

    usuario_abertura_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    usuario_aprovador_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    categoria = db.relationship('AlmoxCategoria', foreign_keys=[categoria_id])
    usuario_abertura = db.relationship('User', foreign_keys=[usuario_abertura_id])
    usuario_aprovador = db.relationship('User', foreign_keys=[usuario_aprovador_id])
    itens = db.relationship('AlmoxInventarioItem', backref='inventario', lazy=True, cascade='all, delete-orphan')


class AlmoxInventarioItem(db.Model):
    __tablename__ = 'almox_inventario_item'
    id = db.Column(db.Integer, primary_key=True)
    inventario_id = db.Column(db.Integer, db.ForeignKey('almox_inventario.id'), nullable=False, index=True)
    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False)

    estoque_sistema_abertura = db.Column(db.Float, nullable=False, default=0.0)
    custo_medio_abertura = db.Column(db.Float, nullable=False, default=0.0)
    quantidade_contada_1 = db.Column(db.Float, nullable=True)
    quantidade_contada_2 = db.Column(db.Float, nullable=True)  # Recontagem para divergências
    quantidade_final = db.Column(db.Float, nullable=True)
    diferenca = db.Column(db.Float, default=0.0)
    valor_diferenca = db.Column(db.Float, default=0.0)
    justificativa_item = db.Column(db.String(300), nullable=True)
    conferido = db.Column(db.Boolean, default=False)

    material = db.relationship('Material')


class MovimentoEstoque(db.Model):
    """Livro Razão / Kardex Auditável do Almoxarifado."""
    __tablename__ = 'almox_movimento_estoque'
    id = db.Column(db.Integer, primary_key=True)
    data_movimento = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    tipo_movimento = db.Column(db.String(60), nullable=False, index=True)
    # Ex: 'Entrada NF', 'Entrada Doação', 'Devolução Unidade', 'Saída Requisição', 'Saída Entrega Direta',
    # 'Saída Distribuição Lote', 'Baixa Técnica', 'Ajuste Inventário (+)', 'Ajuste Inventário (-)',
    # 'Estorno Entrada', 'Estorno Saída'
    quantidade = db.Column(db.Float, nullable=False)          # Positiva p/ entrada, Negativa p/ saída
    valor_unitario = db.Column(db.Float, default=0.0)
    valor_total = db.Column(db.Float, default=0.0)
    saldo_anterior = db.Column(db.Float, nullable=True)
    saldo_apos = db.Column(db.Float, nullable=True)
    custo_medio_apos = db.Column(db.Float, nullable=True)
    justificativa = db.Column(db.Text)
    nota_fiscal = db.Column(db.String(100))
    documento_ref = db.Column(db.String(80), nullable=True)   # Ex: ENT-2026-0001, GUIA-2026-0010, INV-2026-001

    material_id = db.Column(db.Integer, db.ForeignKey('almox_material.id'), nullable=False, index=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    usuario = db.relationship('User', backref='movimentos_estoque')

    fornecedor_id = db.Column(db.Integer, db.ForeignKey('almox_fornecedor.id'), nullable=True)
    fornecedor = db.relationship('Fornecedor', back_populates='movimentacoes')

    requisicao_item_id = db.Column(db.Integer, db.ForeignKey('almox_requisicao_item.id'), nullable=True)
    requisicao_item = db.relationship('RequisicaoItem', backref='movimentos')

    entrada_id = db.Column(db.Integer, db.ForeignKey('almox_entrada.id'), nullable=True)
    entrega_id = db.Column(db.Integer, db.ForeignKey('almox_entrega.id'), nullable=True)
    inventario_id = db.Column(db.Integer, db.ForeignKey('almox_inventario.id'), nullable=True)
    lote_id = db.Column(db.Integer, db.ForeignKey('almox_lote.id'), nullable=True)
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True, index=True)
    setor_id = db.Column(db.Integer, db.ForeignKey('almox_setor.id'), nullable=True, index=True)
    movimento_estornado_id = db.Column(db.Integer, db.ForeignKey('almox_movimento_estoque.id'), nullable=True)

    entrada = db.relationship('AlmoxEntrada', foreign_keys=[entrada_id])
    entrega = db.relationship('AlmoxEntrega', foreign_keys=[entrega_id])
    inventario = db.relationship('AlmoxInventario', foreign_keys=[inventario_id])
    lote = db.relationship('AlmoxLote', foreign_keys=[lote_id])
    escola = db.relationship('Escola', foreign_keys=[escola_id])
    setor = db.relationship('AlmoxSetor', foreign_keys=[setor_id])
		
# ==========================================================
# MÓDULO DE GESTÃO ACADÊMICA (ALINHADO AO CENSO ESCOLAR)
# ==========================================================

class AcadAluno(db.Model):
    __tablename__ = 'acad_aluno'
    id = db.Column(db.Integer, primary_key=True)
    # --- Dados de Identificação (Educacenso / INEP) ---
    nome_completo = db.Column(db.String(200), nullable=False, index=True)
    nome_social = db.Column(db.String(200), nullable=True) # Decreto 8.727/16
    data_nascimento = db.Column(db.Date, nullable=False)
    sexo = db.Column(db.String(20)) # Masculino, Feminino
    cor_raca = db.Column(db.String(50)) # Branca, Preta, Parda, Amarela, Indígena, Não declarada
    filiacao_1 = db.Column(db.String(200)) # Nome da mãe
    filiacao_2 = db.Column(db.String(200)) # Nome do pai
    nacionalidade = db.Column(db.String(50), default='Brasileira')
    uf_nascimento = db.Column(db.String(2))
    municipio_nascimento = db.Column(db.String(100))
    cpf = db.Column(db.String(14), unique=True, nullable=True, index=True)
    rg = db.Column(db.String(20))
    orgao_emissor_rg = db.Column(db.String(20))
    uf_rg = db.Column(db.String(2))
    id_inep = db.Column(db.String(20), unique=True, nullable=True) # Código do Aluno no Censo (12 dígitos)
    nis_aluno = db.Column(db.String(20), nullable=True) # NIS Bolsa Família

    # --- Certidão Civil (Educacenso) ---
    certidao_matricula = db.Column(db.String(35)) # 32 dígitos padrão novo
    certidao_termo = db.Column(db.String(20))
    certidao_folha = db.Column(db.String(20))
    certidao_livro = db.Column(db.String(20))
    certidao_cartorio = db.Column(db.String(150))
    
    # --- Dados dos Responsáveis ---
    nome_responsavel = db.Column(db.String(200))
    cpf_responsavel = db.Column(db.String(14))
    nis_responsavel = db.Column(db.String(20))
    telefone_responsavel = db.Column(db.String(20))
    whatsapp_responsavel = db.Column(db.String(20))
    grau_parentesco = db.Column(db.String(50))
    
    # --- Endereço & Transporte Escolar (Censo) ---
    endereco = db.Column(db.String(300))
    bairro = db.Column(db.String(100))
    cep = db.Column(db.String(10))
    zona_residencia = db.Column(db.String(20), default='Urbana') # Urbana, Rural
    utiliza_transporte_publico = db.Column(db.Boolean, default=False)
    modal_transporte = db.Column(db.String(50)) # Ônibus, Van, Embarcação, Outro
    
    # --- Necessidades Especiais & Saúde (Censo AEE) ---
    necessidade_especial = db.Column(db.Boolean, default=False)
    tipo_necessidade = db.Column(db.Text) # Surdez, Baixa Visão, Cegueira, Autismo/TEA, TDAH, Deficiência Intelectual, etc.
    cid_laudo = db.Column(db.String(20))
    cuidador_dedicado = db.Column(db.Boolean, default=False)
    restricoes_alimentares = db.Column(db.Text)

    status = db.Column(db.String(50), nullable=False, default='Ativo') # Ativo, Inativo, Transferido
    matriculas = db.relationship('AcadMatricula', back_populates='aluno', cascade="all, delete-orphan")


class AcadTurma(db.Model):
    __tablename__ = 'acad_turma'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False) # Ex: "1º Ano - A"
    codigo_inep_turma = db.Column(db.String(20))
    ano_letivo = db.Column(db.Integer, nullable=False)
    turno = db.Column(db.String(50), nullable=False) # Matutino, Vespertino, Noturno, Integral
    etapa_ensino = db.Column(db.String(100), nullable=False) # Ed. Infantil Creche, Ed. Infantil Pré-Escola, Fundamental I, Fundamental II, EJA, AEE
    modalidade = db.Column(db.String(100), nullable=False, default='Regular') # Regular, EJA, AEE
    tipo_atendimento = db.Column(db.String(100), default='Escolarização') # Escolarização, Atendimento Complementar, AEE
    vagas = db.Column(db.Integer, nullable=False, default=30)
    vagas_pne = db.Column(db.Integer, default=5)
    
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=False)
    escola = db.relationship('Escola', back_populates='turmas')
    
    matriculas = db.relationship('AcadMatricula', back_populates='turma', cascade="all, delete-orphan")
    horarios = db.relationship('AcadHorarioAula', backref='turma', cascade="all, delete-orphan")


class AcadMatricula(db.Model):
    __tablename__ = 'acad_matricula'
    id = db.Column(db.Integer, primary_key=True)
    numero_matricula = db.Column(db.String(50), unique=True, nullable=True) # Ex: 2026-ESC01-0042
    data_matricula = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    data_encerramento = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(50), nullable=False, default='Cursando') # Cursando, Transferido, Desistente, Aprovado, Reprovado por Nota, Reprovado por Frequência
    observacoes = db.Column(db.Text)
    
    aluno_id = db.Column(db.Integer, db.ForeignKey('acad_aluno.id'), nullable=False)
    turma_id = db.Column(db.Integer, db.ForeignKey('acad_turma.id'), nullable=False)
    
    aluno = db.relationship('AcadAluno', back_populates='matriculas')
    turma = db.relationship('AcadTurma', back_populates='matriculas')

# Adiciona a relação de volta da Escola para as Turmas
Escola.turmas = db.relationship('AcadTurma', order_by=AcadTurma.id, back_populates='escola')


acad_turma_disciplinas_professores = db.Table('acad_turma_disciplinas_professores',
    db.Column('turma_id', db.Integer, db.ForeignKey('acad_turma.id'), primary_key=True),
    db.Column('disciplina_id', db.Integer, db.ForeignKey('acad_disciplina.id'), primary_key=True),
    db.Column('professor_num_contrato', db.String(50), db.ForeignKey('servidor.num_contrato'), primary_key=True)
)


class AcadDisciplina(db.Model):
    __tablename__ = 'acad_disciplina'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), unique=True, nullable=False)
    area_conhecimento = db.Column(db.String(100))
    codigo = db.Column(db.String(50), nullable=True)


class AcadPeriodo(db.Model):
    __tablename__ = 'acad_periodo'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False) # Ex: "1º Bimestre", "2º Trimestre"
    ano_letivo = db.Column(db.Integer, nullable=False, index=True)
    data_inicio = db.Column(db.Date)
    data_fim = db.Column(db.Date)


class AcadNota(db.Model):
    __tablename__ = 'acad_nota'
    id = db.Column(db.Integer, primary_key=True)
    valor = db.Column(db.Float, nullable=True) # Nota de 0.0 a 10.0
    nota_recuperacao = db.Column(db.Float, nullable=True)
    conceito = db.Column(db.String(20), nullable=True) # Consolidado, Em Construção, Não Consolidado
    faltas_bimestre = db.Column(db.Integer, default=0)

    matricula_id = db.Column(db.Integer, db.ForeignKey('acad_matricula.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('acad_disciplina.id'), nullable=False)
    periodo_id = db.Column(db.Integer, db.ForeignKey('acad_periodo.id'), nullable=False)
    professor_num_contrato = db.Column(db.String(50), db.ForeignKey('servidor.num_contrato'), nullable=True)

    matricula = db.relationship('AcadMatricula', backref='notas')
    disciplina = db.relationship('AcadDisciplina')
    periodo = db.relationship('AcadPeriodo')
    professor = db.relationship('Servidor', foreign_keys=[professor_num_contrato])

    __table_args__ = (db.UniqueConstraint('matricula_id', 'disciplina_id', 'periodo_id', name='_nota_unica_uc'),)


class AcadHorarioAula(db.Model):
    __tablename__ = 'acad_horario_aula'
    id = db.Column(db.Integer, primary_key=True)
    turma_id = db.Column(db.Integer, db.ForeignKey('acad_turma.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('acad_disciplina.id'), nullable=False)
    professor_num_contrato = db.Column(db.String(50), db.ForeignKey('servidor.num_contrato'), nullable=True)
    dia_semana = db.Column(db.String(20), nullable=False) # Segunda, Terça, Quarta, Quinta, Sexta
    ordem_aula = db.Column(db.Integer, nullable=False) # 1, 2, 3, 4, 5
    horario_inicio = db.Column(db.String(10))
    horario_fim = db.Column(db.String(10))

    disciplina = db.relationship('AcadDisciplina')
    professor = db.relationship('Servidor', foreign_keys=[professor_num_contrato])


class AcadFrequenciaDiaria(db.Model):
    __tablename__ = 'acad_frequencia_diaria'
    id = db.Column(db.Integer, primary_key=True)
    data_chamada = db.Column(db.Date, nullable=False, index=True)
    matricula_id = db.Column(db.Integer, db.ForeignKey('acad_matricula.id'), nullable=False)
    turma_id = db.Column(db.Integer, db.ForeignKey('acad_turma.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('acad_disciplina.id'), nullable=True)
    status_presenca = db.Column(db.String(10), nullable=False, default='P') # P = Presente, F = Falta, FJ = Falta Justificada
    justificativa = db.Column(db.Text)
    usuario_registro = db.Column(db.String(100))

    matricula = db.relationship('AcadMatricula', backref='frequencias_diarias')
    turma = db.relationship('AcadTurma')
    disciplina = db.relationship('AcadDisciplina')


class AcadDiarioConteudo(db.Model):
    __tablename__ = 'acad_diario_conteudo'
    id = db.Column(db.Integer, primary_key=True)
    data_aula = db.Column(db.Date, nullable=False, index=True)
    turma_id = db.Column(db.Integer, db.ForeignKey('acad_turma.id'), nullable=False)
    disciplina_id = db.Column(db.Integer, db.ForeignKey('acad_disciplina.id'), nullable=False)
    professor_num_contrato = db.Column(db.String(50), db.ForeignKey('servidor.num_contrato'), nullable=True)
    conteudo_ministrado = db.Column(db.Text, nullable=False)
    habilidades_bncc = db.Column(db.Text)
    tarefa_casa = db.Column(db.Text)

    turma = db.relationship('AcadTurma')
    disciplina = db.relationship('AcadDisciplina')
    professor = db.relationship('Servidor', foreign_keys=[professor_num_contrato])


AcadTurma.disciplinas_professores = db.relationship('Servidor',
    secondary=acad_turma_disciplinas_professores,
    backref=db.backref('turmas_lecionadas', lazy='dynamic'),
    lazy='dynamic'
)


class AcadCalendarioLetivo(db.Model):
    __tablename__ = 'acad_calendario_letivo'
    id = db.Column(db.Integer, primary_key=True)
    ano_letivo = db.Column(db.Integer, nullable=False, default=2026)
    data_evento = db.Column(db.Date, nullable=False, index=True)
    tipo_evento = db.Column(db.String(50), nullable=False)
    descricao = db.Column(db.String(250), nullable=False)
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True)


class AcadConfiguracaoCalendario(db.Model):
    __tablename__ = 'acad_configuracao_calendario'
    id = db.Column(db.Integer, primary_key=True)
    ano_letivo = db.Column(db.Integer, nullable=False, unique=True, default=2026)
    meta_dias_letivos = db.Column(db.Integer, default=200)
    data_inicio_ano = db.Column(db.Date)
    data_fim_ano = db.Column(db.Date)
    data_inicio_ferias = db.Column(db.Date)
    data_fim_ferias = db.Column(db.Date)
    dias_ferias_qtd = db.Column(db.Integer, default=30)
    observacoes = db.Column(db.Text)


class AcadBuscaAtiva(db.Model):
    __tablename__ = 'acad_busca_ativa'
    id = db.Column(db.Integer, primary_key=True)
    data_registro = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    matricula_id = db.Column(db.Integer, db.ForeignKey('acad_matricula.id'), nullable=False)
    tipo_acao = db.Column(db.String(100), nullable=False)
    observacoes = db.Column(db.Text, nullable=False)
    responsavel_registro = db.Column(db.String(100))

    matricula = db.relationship('AcadMatricula', backref='buscas_ativas')

# ==========================================================
# MÓDULO DE ATENDIMENTO EDUCACIONAL ESPECIALIZADO (CAEE)
# ==========================================================

class CaeeAluno(db.Model):
    """
    Prontuário digital do aluno em atendimento no CAEE.
    Este modelo é INDEPENDENTE do AcadAluno.
    """
    __tablename__ = 'caee_aluno'
    id = db.Column(db.Integer, primary_key=True)
    
    # --- Dados de Identificação ---
    nome_completo = db.Column(db.String(200), nullable=False, index=True)
    data_nascimento = db.Column(db.Date, nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=True, index=True)
    escola_origem = db.Column(db.String(200), nullable=True) 
    
    # --- NOVOS CAMPOS ESCOLARES ---
    ano_escolar = db.Column(db.String(50), nullable=True) # Ex: 2º Ano Fundamental
    turno = db.Column(db.String(20), nullable=True) # Manhã, Tarde ou Integral
    
    # --- Lógica de Laudo ---
    aluno_laudado = db.Column(db.Boolean, default=False) 
    cid_diagnostico = db.Column(db.String(20), nullable=True, index=True) 
    necessidade_especifica = db.Column(db.String(200), nullable=True) 
    
    # --- Dados de Filiação / Contato ---
    nome_responsavel = db.Column(db.String(200), nullable=False)
    telefone_responsavel = db.Column(db.String(20), nullable=False)
    endereco = db.Column(db.String(300))
    
    # --- Dados do Prontuário ---
    status = db.Column(db.String(50), nullable=False, default='Em Avaliação')
    prioridade_fila = db.Column(db.String(20), default='Fila de Espera') # 'Fila de Espera' ou 'Urgência'
    status_fluxo = db.Column(db.String(50), default='Aguardando Escuta') # 'Aguardando Escuta', 'Encaminhado', 'Em Atendimento', 'Devolutiva Gerada', 'Desligado'
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    
    # --- Campos de Encaminhamento e Histórico ---
    profissionais_necessarios = db.Column(db.Text, nullable=True) 
    motivo_encaminhamento = db.Column(db.Text, nullable=True)
    atendimento_especializado_escola = db.Column(db.Text, nullable=True)
    historico_saude_externo = db.Column(db.Text, nullable=True)

    # --- Campos de Texto Longo ---
    anamnese = db.Column(db.Text, nullable=True) 
    hipotese_diagnostica = db.Column(db.Text, nullable=True) 
    
    # --- Relacionamentos ---
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=False)
    secretaria = db.relationship('Secretaria', backref='alunos_caee')
    
    planos = db.relationship('CaeePlanoAtendimento', backref='aluno', lazy=True, cascade="all, delete-orphan")
    laudos = db.relationship('CaeeLaudo', backref='aluno', lazy=True, cascade="all, delete-orphan")
    relatorios_periodicos = db.relationship('CaeeRelatorioPeriodico', backref='aluno', lazy=True, cascade="all, delete-orphan")
    
    # A RELAÇÃO linha_tempo NÃO DEVE SER DECLARADA AQUI MANUALMENTE.
    # Ela é criada automaticamente pelo backref definido na classe CaeeLinhaTempo.


class CaeeProfissional(db.Model):
    """
    Cadastro da equipe multidisciplinar do CAEE.
    Este modelo é INDEPENDENTE do Servidor.
    """
    __tablename__ = 'caee_profissional'
    id = db.Column(db.Integer, primary_key=True)
    
    # --- Dados Pessoais / Profissionais ---
    nome_completo = db.Column(db.String(200), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=False, index=True)
    telefone = db.Column(db.String(20), nullable=True)
    
    especialidade = db.Column(db.String(100), nullable=False) # Ex: Psicopedagogo, Fonoaudiólogo, T.O.
    registro_conselho = db.Column(db.String(50), nullable=True) # Ex: CREFONO 12345
    
    status = db.Column(db.String(50), nullable=False, default='Ativo') # Ex: Ativo, Inativo, Férias
    
    # Relacionamento com a Secretaria
    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=False)
    secretaria_prof = db.relationship('Secretaria', backref='profissionais_caee')
    
    planos_atendimento = db.relationship('CaeePlanoAtendimento', backref='profissional', lazy=True)
    
    # (Futuramente, adicionaremos a agenda e os planos aqui)
    # planos_atendimento = db.relationship('CaeePlanoAtendimento', backref='profissional', lazy=True)
    
class CaeePlanoAtendimento(db.Model):
    """
    O PAI - Plano de Atendimento Individual.
    Esta é a tabela que LIGA um Aluno a um Profissional.
    """
    __tablename__ = 'caee_plano_atendimento'
    id = db.Column(db.Integer, primary_key=True)

    # --- Chaves Estrangeiras (As "LIGAÇÕES") ---
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False) # SEM unique=True
     # 'unique=True' garante 1 aluno por plano
    profissional_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=False)

    # --- Dados do Plano ---
    status_plano = db.Column(db.String(50), nullable=False, default='Ativo') # Ex: Ativo, Pausado, Concluído
    data_inicio = db.Column(db.Date, nullable=False, default=datetime.utcnow)

    frequencia_semanal = db.Column(db.Integer, default=1) # Ex: 1, 2, 3 vezes por semana
    duracao_sessao_min = db.Column(db.Integer, default=50) # Ex: 50 minutos

    objetivos_gerais = db.Column(db.Text, nullable=True)
    objetivos_especificos = db.Column(db.Text, nullable=True)
    metodologia = db.Column(db.Text, nullable=True)
    
    sessoes = db.relationship('CaeeSessao', backref='plano', lazy=True, cascade="all, delete-orphan")

    # (Futuramente, adicionaremos as sessões aqui)
    # sessoes = db.relationship('CaeeSessao', backref='plano', lazy=True, cascade="all, delete-orphan")
    
class CaeeSessao(db.Model):
    """
    Representa um único atendimento (sessão) do PAI.
    Este é o "Diário de Bordo" do profissional.
    """
    __tablename__ = 'caee_sessao'
    id = db.Column(db.Integer, primary_key=True)

    # --- Chave Estrangeira (A "LIGAÇÃO") ---
    plano_id = db.Column(db.Integer, db.ForeignKey('caee_plano_atendimento.id'), nullable=False)

    # --- Dados da Sessão ---
    data_sessao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    presenca = db.Column(db.Boolean, nullable=False, default=True) # True = Presente, False = Falta

    atividades_realizadas = db.Column(db.Text, nullable=True)
    observacoes_evolucao = db.Column(db.Text, nullable=True)

    # Guarda quem foi o profissional que registrou (para histórico)
    profissional_nome = db.Column(db.String(200), nullable=False)
    
class CaeeLaudo(db.Model):
    """
    Req #3: Armazena os arquivos de laudo (PDFs, imagens) anexados
    ao prontuário de um aluno do CAEE.
    """
    __tablename__ = 'caee_laudo'
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    
    nome_original = db.Column(db.String(255), nullable=False) # Ex: "laudo_neuro.pdf"
    filename_seguro = db.Column(db.String(255), nullable=False) # Ex: "caee/uuid-abc.pdf"
    descricao = db.Column(db.String(300), nullable=True) # Ex: "Laudo neurológico Dr. João"
    data_upload = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    uploader_nome = db.Column(db.String(200), nullable=False) # Nome de quem fez o upload

class CaeeRelatorioPeriodico(db.Model):
    """
    Req #6: Armazena a Evolução Pedagógica Periódica (ex: Semestral).
    É diferente do Diário de Bordo (CaeeSessao).
    """
    __tablename__ = 'caee_relatorio_periodico'
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=False)
    
    periodo = db.Column(db.String(50), nullable=False) # Ex: "1º Semestre 2025"
    data_relatorio = db.Column(db.DateTime, default=datetime.utcnow)
    
    # O parecer/relatório pedagógico
    relatorio_evolucao = db.Column(db.Text, nullable=False) 
    
    profissional = db.relationship('CaeeProfissional', backref='relatorios_periodicos')    
    
class CaeeLinhaTempo(db.Model):
    """
    Registra a evolução do aluno entre os profissionais (O Fluxo/Encaminhamento).
    Representa cada 'círculo' no desenho do PDF.
    """
    __tablename__ = 'caee_linha_tempo'
    id = db.Column(db.Integer, primary_key=True)
    
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    
    # Quem encaminhou (Origem)
    profissional_origem_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=True)
    
    # Para quem foi encaminhado ou quem atendeu (Destino/Atual)
    profissional_destino_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=True)
    
    # Qual a especialidade/etapa (Ex: "Triagem Social", "Atendimento Psicológico")
    etapa = db.Column(db.String(100), nullable=False)
    
    data_evento = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(50), default='Pendente') # Pendente, Em Andamento, Concluído
    observacao = db.Column(db.Text, nullable=True) # Motivo do encaminhamento

    # --- RELACIONAMENTOS CORRIGIDOS ---
    
    # Esta linha cria o atributo '.aluno' aqui e injeta o atributo '.linha_tempo' no CaeeAluno automaticamente.
    # O cascade garante que se o aluno for deletado, os eventos da linha do tempo dele também sejam.
    aluno = db.relationship('CaeeAluno', backref=db.backref('linha_tempo', lazy=True, cascade="all, delete-orphan"))
    
    # Mantemos as chaves estrangeiras explícitas para os profissionais
    profissional_origem = db.relationship('CaeeProfissional', foreign_keys=[profissional_origem_id])
    profissional_destino = db.relationship('CaeeProfissional', foreign_keys=[profissional_destino_id])   


class CaeeEscutaInicial(db.Model):
    """
    Registro da Escuta Inicial realizada obrigatoriamente pela Assistente Social.
    """
    __tablename__ = 'caee_escuta_inicial'
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    assistente_social_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=True)
    data_escuta = db.Column(db.DateTime, default=datetime.utcnow)
    
    relatorio_resumo = db.Column(db.Text, nullable=False) # Resumo da escuta inicial
    profissionais_destinados = db.Column(db.String(300)) # Ex: "Psicólogo, Fonoaudiólogo"
    observacoes_familia = db.Column(db.Text)
    
    aluno = db.relationship('CaeeAluno', backref=db.backref('escutas', lazy=True, cascade="all, delete-orphan"))
    assistente_social = db.relationship('CaeeProfissional', foreign_keys=[assistente_social_id])


class CaeeDevolutivaEscolar(db.Model):
    """
    Relatório de Devolutiva Escolar gerado após 2+ consultas com o mesmo profissional.
    """
    __tablename__ = 'caee_devolutiva_escolar'
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=False)
    data_emissao = db.Column(db.DateTime, default=datetime.utcnow)
    
    qtd_consultas_realizadas = db.Column(db.Integer, default=2)
    relatorio_devolutiva = db.Column(db.Text, nullable=False)
    orientacoes_sala_regular = db.Column(db.Text)
    
    aluno = db.relationship('CaeeAluno', backref=db.backref('devolutivas', lazy=True, cascade="all, delete-orphan"))
    profissional = db.relationship('CaeeProfissional', foreign_keys=[profissional_id])


class CaeeAgendamento(db.Model):
    """
    Agendamento de consulta na agenda do profissional a partir do encaminhamento da Assistência Social.
    """
    __tablename__ = 'caee_agendamento'
    id = db.Column(db.Integer, primary_key=True)
    aluno_id = db.Column(db.Integer, db.ForeignKey('caee_aluno.id'), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey('caee_profissional.id'), nullable=False)
    data_hora = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(50), default='Agendado') # 'Agendado', 'Realizado', 'Cancelado'
    observacoes = db.Column(db.Text)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    
    aluno = db.relationship('CaeeAluno', backref=db.backref('agendamentos', lazy=True, cascade="all, delete-orphan"))
    profissional = db.relationship('CaeeProfissional', backref=db.backref('agendamentos', lazy=True))


class FiscalContrato(db.Model):
    """ Tabela principal de cadastro e visão geral do contrato. """
    __tablename__ = 'fiscal_contrato'
    id = db.Column(db.Integer, primary_key=True)

    # --- Dados de Identificação ---
    num_contrato = db.Column(db.String(50), unique=True, nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    tipo = db.Column(db.String(100), nullable=False) 
    objeto = db.Column(db.Text, nullable=False)
    processo_licitatorio = db.Column(db.String(150), nullable=True) 

    # --- Dados da Contratada ---
    empresa_contratada = db.Column(db.String(200), nullable=False)
    cnpj = db.Column(db.String(20), nullable=False)
    representante_empresa = db.Column(db.String(150), nullable=True)

    # --- Valores e Vigência ---
    valor_total = db.Column(db.Float, nullable=False)
    valor_mensal_parcela = db.Column(db.Float, nullable=True)
    vigencia_inicio = db.Column(db.Date, nullable=False)
    vigencia_fim = db.Column(db.Date, nullable=False)

    # --- Status e Vínculo ---
    situacao = db.Column(db.String(50), default='Ativo', nullable=False)

    secretaria_id = db.Column(db.Integer, db.ForeignKey('secretaria.id'), nullable=False)

    # Relações:
    anexos = db.relationship('FiscalAnexo', backref='contrato', lazy=True, cascade="all, delete-orphan")
    atestos = db.relationship('FiscalAtestoMensal', backref='contrato', lazy=True, cascade="all, delete-orphan")
    ocorrencias = db.relationship('FiscalOcorrencia', backref='contrato', lazy=True, cascade="all, delete-orphan")


class FiscalAnexo(db.Model):
    """ Documentos (Edital, Contrato PDF, etc.) anexados ao FiscalContrato. """
    __tablename__ = 'fiscal_anexo'
    id = db.Column(db.Integer, primary_key=True)

    contrato_id = db.Column(db.Integer, db.ForeignKey('fiscal_contrato.id'), nullable=False)

    tipo_documento = db.Column(db.String(100), nullable=False) 
    nome_original = db.Column(db.String(255), nullable=False)
    filename_seguro = db.Column(db.String(255), nullable=False) 

    data_upload = db.Column(db.DateTime, default=datetime.utcnow)

# Nota: As classes FiscalAtestoMensal e FiscalOcorrencia ainda não foram adicionadas, mas a FiscalContrato já faz referência a elas. Isso pode causar um erro.

# --- A ÚLTIMA CORREÇÃO NECESSÁRIA ---
# Para evitar um erro de NameError nas classes citadas acima, precisamos adicioná-las (vazias) agora.

class FiscalAtestoMensal(db.Model):
    """ Registro de Execução Mensal/Atesto (Req 133-147). """
    __tablename__ = 'fiscal_atesto_mensal'
    id = db.Column(db.Integer, primary_key=True)
    
    contrato_id = db.Column(db.Integer, db.ForeignKey('fiscal_contrato.id'), nullable=False)
    
    # --- Dados do Atesto ---
    mes_competencia = db.Column(db.String(7), nullable=False) # Ex: 2025/01
    data_atesto = db.Column(db.DateTime, default=datetime.utcnow)
    descricao_servico = db.Column(db.Text, nullable=False)
    
    # Checklists e Conformidade
    conformidade = db.Column(db.String(50), nullable=False) # Aprovado, Reprovado, Aprovado com Ressalvas
    observacoes_fiscal = db.Column(db.Text, nullable=True)
    
    # Evidências e Localização
    evidencia_filename = db.Column(db.String(255), nullable=True) # Upload de evidências (Req 140)
    localizacao_gps = db.Column(db.String(100), nullable=True) # Coordenadas GPS opcionais (Req 141)
    
    # Status e Fiscal
    assinatura_fiscal = db.Column(db.String(100), nullable=False) # Nome do fiscal (Req 142)
    status_atesto = db.Column(db.String(50), default='Pendente', nullable=False) # (Req 143-147)
    
    checklist_respostas = db.relationship('FiscalChecklistResposta', backref='atesto', lazy=True, cascade="all, delete-orphan")


class FiscalOcorrencia(db.Model):
    """ Registro de falhas, problemas e não-conformidades (Req 148-166). """
    __tablename__ = 'fiscal_ocorrencia'
    id = db.Column(db.Integer, primary_key=True)
    
    contrato_id = db.Column(db.Integer, db.ForeignKey('fiscal_contrato.id'), nullable=False)
    
    # --- Dados da Ocorrência ---
    tipo_ocorrencia = db.Column(db.String(100), nullable=False) 
    data_hora = db.Column(db.DateTime, default=datetime.utcnow)
    descricao_detalhada = db.Column(db.Text, nullable=False)
    gravidade = db.Column(db.String(50), nullable=False) # Leve, Média, Grave (Req 162)
    
    evidencia_filename = db.Column(db.String(255), nullable=True) 
    local_ocorrencia = db.Column(db.String(200), nullable=True)
    
    responsavel_registro = db.Column(db.String(100), nullable=False)
    responsavel_analise = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(50), default='Aberta', nullable=False) # Aberta, Resolvida, Encerrada


class FiscalPenalidade(db.Model):
    """ Aplicação de sanções à empresa (Req 196-205). """
    __tablename__ = 'fiscal_penalidade'
    id = db.Column(db.Integer, primary_key=True)
    
    ocorrencia_id = db.Column(db.Integer, db.ForeignKey('fiscal_ocorrencia.id'), nullable=False)
    
    # --- Dados da Penalidade ---
    tipo = db.Column(db.String(100), nullable=False) # Advertência, Multa, Suspensão, Rescisão
    base_legal = db.Column(db.String(200), nullable=True)
    descricao_infracao = db.Column(db.Text, nullable=False)
    valor_multa = db.Column(db.Float, nullable=True)
    data_aplicacao = db.Column(db.Date, default=datetime.utcnow)
    responsavel = db.Column(db.String(100), nullable=False)
    documento_gerado = db.Column(db.String(255), nullable=True)
    
class FiscalChecklistModel(db.Model):
    """ Tabela mestre para os modelos de checklist (Ex: Transporte Escolar). """
    __tablename__ = 'fiscal_checklist_modelo'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False) # Ex: Checklist Transporte Escolar
    tipo_contrato_associado = db.Column(db.String(100), nullable=False) # Ex: Transporte, Merenda, Obra
    
    itens = db.relationship('FiscalChecklistItem', backref='modelo', lazy=True, cascade="all, delete-orphan")


class FiscalChecklistItem(db.Model):
    """ Item/Pergunta dentro de um modelo de Checklist (Ex: 'Pneus em bom estado?'). """
    __tablename__ = 'fiscal_checklist_item'
    id = db.Column(db.Integer, primary_key=True)
    modelo_id = db.Column(db.Integer, db.ForeignKey('fiscal_checklist_modelo.id'), nullable=False)
    
    descricao = db.Column(db.String(255), nullable=False) # A pergunta em si
    
    # Tipo de Resposta: 'Sim/Não', 'Texto', 'Numérico'
    tipo_resposta = db.Column(db.String(50), nullable=False, default='Sim/Não') 

class FiscalChecklistResposta(db.Model):
    """ Armazena a Resposta do Fiscal para um item específico durante um Atesto. """
    __tablename__ = 'fiscal_checklist_resposta'
    id = db.Column(db.Integer, primary_key=True)
    
    # Liga a Resposta ao Atesto mensal
    atesto_id = db.Column(db.Integer, db.ForeignKey('fiscal_atesto_mensal.id'), nullable=False)
    
    # Liga a Resposta à Pergunta original (para rastreabilidade)
    item_id = db.Column(db.Integer, db.ForeignKey('fiscal_checklist_item.id'), nullable=False)
    
    item = db.relationship('FiscalChecklistItem')
    
    # O Valor da Resposta (Sim/Não, ou texto, ou número)
    valor_resposta = db.Column(db.String(255), nullable=False)    

class FiscalNotaFiscal(db.Model):
    """ Registro de Notas Fiscais para rastrear o valor gasto. """
    __tablename__ = 'fiscal_nota_fiscal'
    id = db.Column(db.Integer, primary_key=True)
    
    contrato_id = db.Column(db.Integer, db.ForeignKey('fiscal_contrato.id'), nullable=False)
    
    # Detalhes da Nota
    numero_nf = db.Column(db.String(100), nullable=False)
    data_emissao = db.Column(db.Date, nullable=False)
    valor = db.Column(db.Float, nullable=False)
    
    # Referência (opcional, se quiser ligar ao Atesto Mensal)
    atesto_id = db.Column(db.Integer, db.ForeignKey('fiscal_atesto_mensal.id'), nullable=True)

    data_registro = db.Column(db.DateTime, default=datetime.utcnow)
    usuario_registro = db.Column(db.String(100), nullable=False) 
    
class DocumentoAssinado(db.Model):
    __tablename__ = "documento_assinado"
    id = db.Column(db.Integer, primary_key=True)
    
    # Dados do Documento
    nome_documento = db.Column(db.String(300), nullable=False)
    codigo_validade = db.Column(db.String(100), unique=True, nullable=False) # Chave para validação
    data_assinatura = db.Column(db.DateTime, default=datetime.utcnow)
    
    filename_seguro = db.Column(db.String(300), nullable=True)
    
    # Relações com quem assinou (o sistema insere a assinatura do Servidor)
    servidor_cpf = db.Column(db.String(14), db.ForeignKey("servidor.cpf"), nullable=False) # CPF do servidor que será inserido na assinatura
    servidor = db.relationship("Servidor", backref="documentos_selados")
    
    # Relação com o usuário que operou o sistema para fazer a assinatura
    usuario_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    assinante = db.relationship("User", backref="documentos_assinados_operados")
    
    # Posição da assinatura (Para futura expansão)
    pos_x = db.Column(db.Float, nullable=True) 
    pos_y = db.Column(db.Float, nullable=True)
    pagina = db.Column(db.Integer, default=1)

# --- IMPORTANTE ---
# Você também precisa garantir que a classe FiscalContrato tenha esta relação.
# Se FiscalContrato já estiver definida, adicione esta linha dentro dela:
# FiscalContrato.notas_fiscais = db.relationship('FiscalNotaFiscal', backref='contrato', lazy=True, cascade="all, delete-orphan")
    # Adicione esta relação na classe FiscalContrato (se ainda não estiver lá)
    # FiscalContrato.notas_fiscais = db.relationship('FiscalNotaFiscal', backref='contrato', lazy=True, cascade="all, delete-orphan")    
    
class AgricultorFamiliar(db.Model):
    __tablename__ = 'pnae_agricultor'
    id = db.Column(db.Integer, primary_key=True)
    
    # 1. Dados da Entidade/Fornecedor
    tipo_fornecedor = db.Column(db.String(50), nullable=False) # Individual, Grupo Formal, Informal, etc.
    razao_social = db.Column(db.String(200), nullable=False)
    nome_fantasia = db.Column(db.String(200))
    cpf_cnpj = db.Column(db.String(20), unique=True, nullable=False)
    
    # DAP/CAF
    dap_caf_numero = db.Column(db.String(50))
    dap_caf_tipo = db.Column(db.String(50))
    dap_caf_validade = db.Column(db.Date)
    
    # Representante Legal (para grupos)
    representante_nome = db.Column(db.String(200))
    representante_rg = db.Column(db.String(20))
    representante_rg_orgao = db.Column(db.String(20))
    representante_rg_emissao = db.Column(db.Date)
    
    telefone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    
    # 2. Endereço / Local de Produção
    endereco_completo = db.Column(db.String(300))
    zona = db.Column(db.String(20)) # Urbana / Rural
    comunidade = db.Column(db.String(150))
    latitude = db.Column(db.String(20))
    longitude = db.Column(db.String(20))
    descricao_propriedade = db.Column(db.Text)
    area_total_ha = db.Column(db.Float)
    
    # 5. Capacidade de Entrega (Resumo)
    frequencia_entrega = db.Column(db.String(100)) # Ex: Semanal
    dias_horarios = db.Column(db.String(200))
    possui_transporte = db.Column(db.Boolean, default=False)
    responsavel_entrega = db.Column(db.String(150))
    local_entrega_preferencia = db.Column(db.String(50)) # Escola, Depósito, Ambos
    
    # Indicadores e Controle
    status = db.Column(db.String(20), default='Ativo') # Ativo, Inadimplente, Pendente
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamentos
    documentos = db.relationship('DocumentoAgricultor', backref='agricultor', cascade="all, delete-orphan")
    contratos = db.relationship('ContratoPNAE', backref='agricultor', cascade="all, delete-orphan")

class DocumentoAgricultor(db.Model):
    __tablename__ = 'pnae_documento'
    id = db.Column(db.Integer, primary_key=True)
    agricultor_id = db.Column(db.Integer, db.ForeignKey('pnae_agricultor.id'), nullable=False)
    
    tipo = db.Column(db.String(100), nullable=False) # CND Federal, Projeto Venda, Comprovante Residência
    numero_ref = db.Column(db.String(50)) # Para número do projeto de venda ou certidão
    filename = db.Column(db.String(255), nullable=False)
    data_validade = db.Column(db.Date)
    data_upload = db.Column(db.DateTime, default=datetime.utcnow)

class ContratoPNAE(db.Model):
    __tablename__ = 'pnae_contrato'
    id = db.Column(db.Integer, primary_key=True)
    agricultor_id = db.Column(db.Integer, db.ForeignKey('pnae_agricultor.id'), nullable=False)
    
    numero_contrato = db.Column(db.String(50), nullable=False)
    chamada_publica = db.Column(db.String(100)) # Edital/Chamada
    
    data_inicio = db.Column(db.Date, nullable=False)
    data_termino = db.Column(db.Date, nullable=False)
    valor_total = db.Column(db.Float, nullable=False, default=0.0)
    
    observacoes = db.Column(db.Text)
    
    itens = db.relationship('ItemProjetoVenda', backref='contrato', cascade="all, delete-orphan")
    entregas = db.relationship('EntregaPNAE', backref='contrato', cascade="all, delete-orphan")

    @property
    def valor_executado(self):
        return sum(e.valor_total for e in self.entregas if e.status == 'Aprovado')

    @property
    def saldo(self):
        return self.valor_total - self.valor_executado

class ItemProjetoVenda(db.Model):
    """ Produtos acordados no Projeto de Venda (O que ele vai vender) """
    __tablename__ = 'pnae_item_projeto'
    id = db.Column(db.Integer, primary_key=True)
    contrato_id = db.Column(db.Integer, db.ForeignKey('pnae_contrato.id'), nullable=False)
    
    # 4. Produtos Disponíveis / Contratados
    nome_produto = db.Column(db.String(150), nullable=False)
    categoria = db.Column(db.String(50)) # Hortifruti, Proteína...
    unidade_medida = db.Column(db.String(20))
    
    quantidade_total = db.Column(db.Float, nullable=False) # Volume ofertado
    preco_unitario = db.Column(db.Float, nullable=False)
    
    tipo_producao = db.Column(db.String(50)) # Orgânica, Convencional
    sazonalidade = db.Column(db.String(200)) # Ex: "Jan, Fev, Mar"
    periodicidade = db.Column(db.String(50)) # Semanal, Quinzenal
    
class EntregaPNAE(db.Model):
    """ 7. Histórico de Entregas (Execução do contrato) """
    __tablename__ = 'pnae_entrega'
    id = db.Column(db.Integer, primary_key=True)
    contrato_id = db.Column(db.Integer, db.ForeignKey('pnae_contrato.id'), nullable=False)
    
    data_entrega = db.Column(db.Date, nullable=False)
    numero_nota_fiscal = db.Column(db.String(50))
    recibo_filename = db.Column(db.String(255)) # Upload
    
    responsavel_recebimento = db.Column(db.String(150))
    status = db.Column(db.String(20), default='Pendente') # Pendente, Aprovado, Rejeitado
    
    valor_total = db.Column(db.Float, default=0.0)
    observacoes = db.Column(db.Text)
    
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=True)
    
    # Itens desta entrega específica (JSON ou tabela separada, simplificado aqui como texto detalhado ou JSON)
    itens_json = db.Column(db.Text) # Ex: [{"produto": "Alface", "qtd": 10, "valor": 50.00}]
    
class ConfiguracaoPNAE(db.Model):
    __tablename__ = 'pnae_configuracao'
    id = db.Column(db.Integer, primary_key=True)
    ano = db.Column(db.Integer, unique=True, nullable=False)
    valor_total_repasse = db.Column(db.Float, nullable=False) # Valor total recebido do FNDE
    
    @property
    def meta_percentual(self):
        # Regra da Lei 15.226/2025
        if self.ano >= 2026:
            return 45.0
        return 30.0
        
    @property
    def valor_meta_minima(self):
        return self.valor_total_repasse * (self.meta_percentual / 100)    

class RelatorioTecnico(db.Model):
    __tablename__ = 'relatorios_tecnicos'

    id = db.Column(db.Integer, primary_key=True)
    tipo_documento = db.Column(db.String(50), nullable=False)
    numero_documento = db.Column(db.String(50), nullable=False)
    data_emissao = db.Column(db.Date, nullable=False)
    local_emissao = db.Column(db.String(100), nullable=False)
    
    vocativo = db.Column(db.String(50))
    destinatario_nome = db.Column(db.String(100), nullable=False)
    destinatario_cargo = db.Column(db.String(100))
    
    assunto = db.Column(db.String(200), nullable=False)
    corpo_texto = db.Column(db.Text, nullable=False)
    
    fecho = db.Column(db.String(50))
    responsavel_assinatura = db.Column(db.String(100), nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    anexos = db.relationship('RelatorioAnexo', backref='relatorio', lazy=True, cascade="all, delete-orphan")

class RelatorioAnexo(db.Model):
    __tablename__ = 'relatorio_anexo'
    id = db.Column(db.Integer, primary_key=True)
    relatorio_id = db.Column(db.Integer, db.ForeignKey('relatorios_tecnicos.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False) # Nome do arquivo salvo no servidor
    nome_original = db.Column(db.String(255), nullable=False) # Nome original do arquivo enviado
    descricao = db.Column(db.String(255)) # Descrição opcional (ex: "Foto da despensa")
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)

class ChamadoTecnico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    
    # Vínculos com o que você já tem
    solicitante_cpf = db.Column(db.String(14), db.ForeignKey('servidor.cpf'), nullable=False)
    patrimonio_id = db.Column(db.Integer, db.ForeignKey('patrimonio.id'), nullable=True) # Se for um item específico
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=False)
    
    # Detalhes do Problema
    categoria = db.Column(db.String(50)) # Internet, Computador, Impressora, etc.
    descricao_problema = db.Column(db.Text, nullable=False)
    prioridade = db.Column(db.String(20), default='Média') # Baixa, Média, Alta
    
    # Fluxo de Atendimento
    status = db.Column(db.String(20), default='Aberto') # Aberto, Em Andamento, Aguardando Peça, Finalizado
    data_abertura = db.Column(db.DateTime, default=datetime.utcnow)
    tecnico_responsavel = db.Column(db.String(100)) # Nome do técnico que assumiu    
    
class LaudoTecnicoHelpdesk(db.Model): # Alterado de RelatorioTecnico para LaudoTecnicoHelpdesk
    __tablename__ = 'helpdesk_laudo_tecnico' # Nome explícito da tabela
    id = db.Column(db.Integer, primary_key=True)
    chamado_id = db.Column(db.Integer, db.ForeignKey('chamado_tecnico.id'), unique=True)
    
    # Diagnóstico e Solução
    laudo_tecnico = db.Column(db.Text, nullable=False)
    pecas_substituidas = db.Column(db.String(255)) 
    situacao_final = db.Column(db.String(50)) 
    data_conclusao = db.Column(db.DateTime, default=datetime.utcnow)   

class PedidoEmpresa(db.Model):
    __tablename__ = 'pedidos_empresa'
    id = db.Column(db.Integer, primary_key=True)
    data_pedido = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Rascunho')  # Rascunho ou Enviado
    solicitante = db.Column(db.String(100))
    itens = db.relationship('PedidoEmpresaItem', backref='pedido', cascade="all, delete-orphan")

class PedidoEmpresaItem(db.Model):
    __tablename__ = 'pedidos_empresa_itens'
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey('pedidos_empresa.id'))
    produto_id = db.Column(db.Integer, db.ForeignKey('produto_merenda.id'))
    quantidade = db.Column(db.Float, nullable=False)
    especificacao = db.Column(db.String(255))
    
    produto = db.relationship('ProdutoMerenda')    
    
class FichaDistribuicao(db.Model):
    __tablename__ = 'ficha_distribuicao'
    id = db.Column(db.Integer, primary_key=True)
    escola_id = db.Column(db.Integer, db.ForeignKey('escola.id'), nullable=False)
    mes_referencia = db.Column(db.String(20), nullable=False)
    ano_referencia = db.Column(db.Integer, nullable=False)
    tipo_genero = db.Column(db.String(50), nullable=False)
    data_emissao = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Pendente')
    
    # Relacionamentos
    itens = db.relationship('FichaDistribuicaoItem', backref='ficha', cascade="all, delete-orphan")
    escola = db.relationship('Escola', backref='fichas_distribuicao')

class FichaDistribuicaoItem(db.Model):
    __tablename__ = 'ficha_distribuicao_item'
    id = db.Column(db.Integer, primary_key=True)
    ficha_id = db.Column(db.Integer, db.ForeignKey('ficha_distribuicao.id'))
    produto_id = db.Column(db.Integer, db.ForeignKey('produto_merenda.id'))
    quantidade = db.Column(db.Float, nullable=False) # Quantidade convertida na unidade base
    tipo_unidade = db.Column(db.String(20), default='base') # 'master' ou 'base'
    unidade_movimento = db.Column(db.String(20)) # Ex: 'CX', 'FRD', 'UNID', 'KG'
    quantidade_embalagem = db.Column(db.Float) # Quantidade digitada na embalagem
    fator_utilizado = db.Column(db.Float, default=1.0) # Fator de conversão utilizado
    observacao = db.Column(db.String(200))
    
    produto = db.relationship('ProdutoMerenda')  
    
    
    
class SetorTransporte(db.Model):
    __tablename__ = 'setor_transporte'
    id = db.Column(db.Integer, primary_key=True)
    codigo_setor = db.Column(db.String(20), unique=True, nullable=False) # Código para login do setor
    nome_setor = db.Column(db.String(100), nullable=False)

class SolicitacaoVeiculo(db.Model):
    __tablename__ = 'solicitacao_veiculo'
    id = db.Column(db.Integer, primary_key=True)
    setor_id = db.Column(db.Integer, db.ForeignKey('setor_transporte.id'), nullable=False)
    
    setor = db.relationship('SetorTransporte', backref='solicitacoes')
    data_solicitada = db.Column(db.Date, nullable=False)
    motivo = db.Column(db.String(255), nullable=False)
    horario_saida = db.Column(db.Time, nullable=False)
    horario_chegada = db.Column(db.Time, nullable=False)
    responsavel = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='Pendente') # Pendente, Aprovada, Reprovada, Cancelada
    justificativa = db.Column(db.Text, nullable=True)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)    
    
    # Adicionando o server_default para evitar quebrar o banco de dados atual
    veiculo_solicitado = db.Column(db.String(50), nullable=False, server_default='NÃO INFORMADO')
    
class ConfiguracaoSistema(db.Model):
    __tablename__ = 'configuracao_sistema'
    id = db.Column(db.Integer, primary_key=True)
    chave_unica = db.Column(db.String(50), default="GLOBAL", unique=True)

    # Modo de manutenção e agendamento
    manutencao_ativa = db.Column(db.Boolean, default=False)
    manutencao_titulo = db.Column(db.String(160), nullable=True)
    manutencao_mensagem = db.Column(db.Text, nullable=True)
    manutencao_previsao_retorno = db.Column(db.DateTime, nullable=True)
    manutencao_inicio_agendado = db.Column(db.DateTime, nullable=True)
    manutencao_fim_agendado = db.Column(db.DateTime, nullable=True)
    bloquear_portal_setor = db.Column(db.Boolean, default=True)

    # Modo somente leitura (congelamento de gravação)
    modo_somente_leitura = db.Column(db.Boolean, default=False)
    somente_leitura_mensagem = db.Column(db.Text, nullable=True)

    # Bloqueios granulares (armazenados como JSON string)
    modulos_bloqueados = db.Column(db.Text, nullable=True)
    perfis_bloqueados = db.Column(db.Text, nullable=True)
    secretarias_bloqueadas = db.Column(db.Text, nullable=True)

    # Banner fixo no topo (aviso contínuo não-bloqueante)
    banner_ativo = db.Column(db.Boolean, default=False)
    banner_tipo = db.Column(db.String(20), default="warning")
    banner_mensagem = db.Column(db.Text, nullable=True)

    # Controle de sessão global (incrementar derruba todas as sessões não-admin)
    versao_sessao = db.Column(db.Integer, default=1)

    # Campos legados mantidos por compatibilidade
    mensagem_alerta = db.Column(db.Text, nullable=True)
    exibir_alerta = db.Column(db.Boolean, default=False)

    # Auditoria
    atualizado_por = db.Column(db.String(80), nullable=True)
    atualizado_em = db.Column(db.DateTime, nullable=True)


class ComunicadoSistema(db.Model):
    __tablename__ = 'comunicado_sistema'
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(180), nullable=False)
    mensagem = db.Column(db.Text, nullable=False)
    tipo = db.Column(db.String(20), nullable=False, default='info')  # info, warning, danger, success
    frequencia = db.Column(db.String(30), nullable=False, default='uma_vez')  # uma_vez, diario, cada_login, ciencia_obrigatoria
    exigir_ciencia = db.Column(db.Boolean, default=False)
    publico_roles = db.Column(db.Text, nullable=True)        # JSON list (vazio = todos)
    publico_secretarias = db.Column(db.Text, nullable=True)  # JSON list de IDs (vazio = todas)
    link_texto = db.Column(db.String(120), nullable=True)
    link_url = db.Column(db.String(500), nullable=True)
    inicio_em = db.Column(db.DateTime, nullable=True)
    fim_em = db.Column(db.DateTime, nullable=True)
    ativo = db.Column(db.Boolean, default=True)
    criado_por = db.Column(db.String(80), nullable=True)
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    leituras = db.relationship(
        'ComunicadoLeitura',
        backref='comunicado',
        lazy=True,
        cascade='all, delete-orphan'
    )


class ComunicadoLeitura(db.Model):
    __tablename__ = 'comunicado_leitura'
    id = db.Column(db.Integer, primary_key=True)
    comunicado_id = db.Column(db.Integer, db.ForeignKey('comunicado_sistema.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id', ondelete='CASCADE'), nullable=False)
    lido_em = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    confirmado_ciencia = db.Column(db.Boolean, default=False)
    ip_address = db.Column(db.String(45), nullable=True)

    usuario = db.relationship('User', foreign_keys=[user_id])
    
class CaeeEscola(db.Model):
    __tablename__ = 'caee_escolas'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(255), nullable=False)
    codigo_inep = db.Column(db.String(50))
    endereco = db.Column(db.String(255))
    diretor_responsavel = db.Column(db.String(255))
    secretaria_id = db.Column(db.Integer) # Vinculo com a prefeitura logada
    status = db.Column(db.String(50), default='Ativa')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<CaeeEscola {self.nome}>'    


class MotoristaContratado(db.Model):
    __tablename__ = 'motorista_contratado'
    
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(200), nullable=False)
    cpf = db.Column(db.String(14), nullable=False)
    rota = db.Column(db.String(200), nullable=False)
    tem_monitor = db.Column(db.Boolean, default=False)
    monitor_nome = db.Column(db.String(200), nullable=True)
    monitor_cpf = db.Column(db.String(14), nullable=True)
    veiculo = db.Column(db.String(100), nullable=False)
    veiculo_placa = db.Column(db.String(10), nullable=False)
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    
    # Dados Bancários
    banco = db.Column(db.String(100), nullable=False)
    agencia = db.Column(db.String(20), nullable=False)
    conta = db.Column(db.String(30), nullable=False)
    tipo_conta = db.Column(db.String(50), nullable=False)
    valor_recebe = db.Column(db.Float, nullable=False, default=0.0)
    
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    
    folhas = db.relationship('FolhaPagamentoContratado', backref='motorista', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<MotoristaContratado {self.nome}>'


class FolhaPagamentoContratado(db.Model):
    __tablename__ = 'folha_pagamento_contratado'
    
    id = db.Column(db.Integer, primary_key=True)
    motorista_id = db.Column(db.Integer, db.ForeignKey('motorista_contratado.id'), nullable=True)
    mes_referencia = db.Column(db.String(50), nullable=False)
    data_emissao = db.Column(db.DateTime, default=datetime.utcnow)
    valor = db.Column(db.Float, nullable=False)
    arquivo_pdf = db.Column(db.String(255), nullable=False)
    codigo_autenticacao = db.Column(db.String(50), nullable=True)
    qtd_motoristas = db.Column(db.Integer, default=1)
    dados_json = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f'<FolhaPagamentoContratado {self.id} - {self.mes_referencia}>'


class EntregaGasEscola(db.Model):
    __tablename__ = "entrega_gas_escola"

    id = db.Column(db.Integer, primary_key=True)
    codigo_comprovante = db.Column(db.String(30), unique=True, nullable=False)
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), nullable=False)
    escola = db.relationship("Escola", backref=db.backref("entregas_gas", lazy=True, order_by="EntregaGasEscola.data_entrega.desc()"))

    tipo_botijao = db.Column(db.String(20), default="P13")  # P13, P20, P45
    quantidade = db.Column(db.Integer, default=1, nullable=False)
    data_entrega = db.Column(db.Date, nullable=False)
    hora_entrega = db.Column(db.String(10), nullable=True)

    fornecedor = db.Column(db.String(150), nullable=True)
    numero_lacre_nf = db.Column(db.String(100), nullable=True)
    valor_unitario = db.Column(db.Float, default=0.0)
    valor_total = db.Column(db.Float, default=0.0)

    dias_duracao_estimada = db.Column(db.Integer, default=20)
    data_prevista_fim = db.Column(db.Date, nullable=True)

    recebedor_nome = db.Column(db.String(150), nullable=False)
    recebedor_cargo = db.Column(db.String(100), nullable=True)
    recebedor_cpf = db.Column(db.String(20), nullable=True)
    entregador_nome = db.Column(db.String(150), nullable=True)

    observacoes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), default="Ativo")  # Ativo, Finalizado, Cancelado
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    criado_por = db.Column(db.String(80), nullable=True)

    def __repr__(self):
        return f"<EntregaGasEscola {self.codigo_comprovante} - Escola {self.escola_id}>"


class ConfiguracaoGasEscola(db.Model):
    __tablename__ = "configuracao_gas_escola"

    id = db.Column(db.Integer, primary_key=True)
    escola_id = db.Column(db.Integer, db.ForeignKey("escola.id"), unique=True, nullable=False)
    escola = db.relationship("Escola", backref=db.backref("config_gas", uselist=False))

    dias_estimados_por_botijao = db.Column(db.Integer, default=20)
    tipo_botijao_padrao = db.Column(db.String(20), default="P13")
    qtd_fogoes = db.Column(db.Integer, default=1)
    media_refeicoes_dia = db.Column(db.Integer, default=0)
    observacoes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<ConfiguracaoGasEscola Escola {self.escola_id}>"


# ==============================================================================
# MÓDULO DE AUDITORIA ANALÍTICA — AGRICULTURA FAMILIAR / PNAE (FNDE)
# ==============================================================================

class PnaeNormaRegra(db.Model):
    """Base normativa configurável para auditoria do PNAE (Lei 11.947/2009, Res. CD/FNDE nº 4/2026 e nº 17/2026)."""
    __tablename__ = "pnae_norma_regra"

    id = db.Column(db.Integer, primary_key=True)
    codigo = db.Column(db.String(40), unique=True, nullable=False, index=True)
    nome_exigencia = db.Column(db.String(220), nullable=False)
    numero_legislacao = db.Column(db.String(160), nullable=False)
    dispositivo = db.Column(db.String(120), nullable=False)  # Artigo, parágrafo ou inciso
    descricao_obrigacao = db.Column(db.Text, nullable=False)
    criterio_verificacao = db.Column(db.Text, nullable=False)
    dados_necessarios = db.Column(db.Text, nullable=False)
    gravidade = db.Column(db.String(30), nullable=False, default="ALTA")  # CRITICA, ALTA, MEDIA, BAIXA
    orientacao_regularizacao = db.Column(db.Text, nullable=False)
    parametros_json = db.Column(db.Text, nullable=True)  # Ex: {"limite_individual": 40000.0, "alerta_amarelo": 35000.0}
    versao_normativa = db.Column(db.String(40), nullable=False, default="2026.2-RES17")
    ativa = db.Column(db.Boolean, default=True, nullable=False)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<PnaeNormaRegra {self.codigo} ({self.numero_legislacao})>"


class PnaeAssociadoGrupo(db.Model):
    """Relação de agricultores familiares associados a um Grupo Formal (Associação/Cooperativa) ou Grupo Informal."""
    __tablename__ = "pnae_associado_grupo"

    id = db.Column(db.Integer, primary_key=True)
    agricultor_grupo_id = db.Column(db.Integer, db.ForeignKey("pnae_agricultor.id"), nullable=False, index=True)
    nome = db.Column(db.String(200), nullable=False)
    cpf = db.Column(db.String(20), nullable=True)
    caf_pf_numero = db.Column(db.String(60), nullable=True)
    caf_pf_validade = db.Column(db.Date, nullable=True)
    inscrito_caf_pj = db.Column(db.Boolean, default=False, nullable=False)
    consta_projeto_venda = db.Column(db.Boolean, default=False, nullable=False)
    producao_propria = db.Column(db.Boolean, default=False, nullable=False)
    mulher_agricultora = db.Column(db.Boolean, default=False, nullable=False)
    ativo = db.Column(db.Boolean, default=True, nullable=False)
    observacoes = db.Column(db.Text, nullable=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    grupo = db.relationship("AgricultorFamiliar", backref=db.backref("associados_grupo", lazy=True, cascade="all, delete-orphan"))

    def is_elegivel(self, data_ref=None):
        """Verifica se o associado cumpre todos os requisitos normativos para compor o NAF (VMC = NAF x R$ 40.000)."""
        ref = data_ref or date.today()
        if not self.ativo:
            return False
        if not (self.caf_pf_numero and self.caf_pf_numero.strip()):
            return False
        if self.caf_pf_validade and self.caf_pf_validade < ref:
            return False
        return bool(self.inscrito_caf_pj and self.consta_projeto_venda and self.producao_propria)


class PnaeAuditoriaDocumentoStatus(db.Model):
    """Checklist documental auditável por fornecedor e exercício (sem alterar tabela original pnae_documento)."""
    __tablename__ = "pnae_auditoria_documento_status"

    id = db.Column(db.Integer, primary_key=True)
    agricultor_id = db.Column(db.Integer, db.ForeignKey("pnae_agricultor.id"), nullable=False, index=True)
    exercicio = db.Column(db.Integer, nullable=False, default=lambda: date.today().year, index=True)
    codigo_doc = db.Column(db.String(60), nullable=False)
    nome_documento = db.Column(db.String(150), nullable=False)
    situacao = db.Column(db.String(40), nullable=False, default="DOCUMENTO PENDENTE DE CONFERÊNCIA")
    # DOCUMENTO REGULAR, DOCUMENTO AUSENTE, DOCUMENTO VENCIDO, DOCUMENTO PENDENTE DE CONFERÊNCIA, DOCUMENTO NÃO APLICÁVEL
    data_validade = db.Column(db.Date, nullable=True)
    arquivo_url = db.Column(db.String(500), nullable=True)  # Supabase Storage
    observacao = db.Column(db.Text, nullable=True)
    usuario_conferencia = db.Column(db.String(100), nullable=True)
    data_conferencia = db.Column(db.DateTime, default=datetime.utcnow)

    agricultor = db.relationship("AgricultorFamiliar", backref=db.backref("checklist_documentos_auditoria", lazy=True))


class PnaePagamentoRegistro(db.Model):
    """Registro complementar de pagamentos/ordens bancárias para conferência cruzada na auditoria financeira (read-only nos contratos)."""
    __tablename__ = "pnae_pagamento_registro"

    id = db.Column(db.Integer, primary_key=True)
    agricultor_id = db.Column(db.Integer, db.ForeignKey("pnae_agricultor.id"), nullable=False, index=True)
    contrato_id = db.Column(db.Integer, db.ForeignKey("pnae_contrato.id"), nullable=True, index=True)
    entrega_id = db.Column(db.Integer, db.ForeignKey("pnae_entrega.id"), nullable=True)
    exercicio = db.Column(db.Integer, nullable=False, default=lambda: date.today().year, index=True)
    data_pagamento = db.Column(db.Date, nullable=False)
    numero_ordem_bancaria = db.Column(db.String(80), nullable=True)
    numero_nota_fiscal = db.Column(db.String(60), nullable=True)
    valor_pago = db.Column(db.Float, nullable=False, default=0.0)
    emitido_nome_mulher = db.Column(db.Boolean, default=False)
    comprovante_url = db.Column(db.String(500), nullable=True)  # Supabase Storage
    observacoes = db.Column(db.Text, nullable=True)
    usuario_registro = db.Column(db.String(100), nullable=True)
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)

    agricultor = db.relationship("AgricultorFamiliar", backref=db.backref("pagamentos_auditoria", lazy=True))
    contrato = db.relationship("ContratoPNAE", backref=db.backref("pagamentos_auditoria", lazy=True))
    entrega = db.relationship("EntregaPNAE", backref=db.backref("pagamentos_auditoria", lazy=True))


class PnaeAuditoriaJustificativa(db.Model):
    """Registro de justificativas administrativas, providências e histórico de regularização por pendência."""
    __tablename__ = "pnae_auditoria_justificativa"

    id = db.Column(db.Integer, primary_key=True)
    chave_pendencia = db.Column(db.String(160), nullable=False, index=True)  # Chave determinística da ocorrência
    exercicio = db.Column(db.Integer, nullable=False, index=True)
    agricultor_id = db.Column(db.Integer, db.ForeignKey("pnae_agricultor.id"), nullable=True, index=True)
    contrato_id = db.Column(db.Integer, db.ForeignKey("pnae_contrato.id"), nullable=True)
    categoria = db.Column(db.String(80), nullable=False)
    grau_risco = db.Column(db.String(30), nullable=False, default="AMARELO")
    descricao_pendencia = db.Column(db.Text, nullable=False)
    justificativa_administrativa = db.Column(db.Text, nullable=False)
    providencia_adotada = db.Column(db.Text, nullable=True)
    setor_responsavel = db.Column(db.String(120), nullable=True)
    prazo_sugerido = db.Column(db.Date, nullable=True)
    status_resolucao = db.Column(db.String(40), nullable=False, default="Em Análise")
    # Aberta, Em Análise, Em Regularização, Justificada, Regularizada
    documento_comprobatorio_url = db.Column(db.String(500), nullable=True)  # Supabase Storage
    usuario_registro = db.Column(db.String(100), nullable=False)
    data_registro = db.Column(db.DateTime, default=datetime.utcnow)
    historico_json = db.Column(db.Text, nullable=True)  # Lista cronológica de atualizações

    agricultor = db.relationship("AgricultorFamiliar", backref=db.backref("justificativas_auditoria", lazy=True))


class PnaeAuditoriaHistorico(db.Model):
    """Trilha imutável de auditorias e relatórios gerados (rastreabilidade para SEME, CAE e Controle Interno)."""
    __tablename__ = "pnae_auditoria_historico"

    id = db.Column(db.Integer, primary_key=True)
    codigo_relatorio = db.Column(db.String(50), unique=True, nullable=False, index=True)
    tipo_relatorio = db.Column(db.String(60), nullable=False)  # PDF Completo, PDF Pendências, PDF Individual, PDF Associações, Excel
    exercicio = db.Column(db.Integer, nullable=False, index=True)
    usuario_responsavel = db.Column(db.String(120), nullable=False)
    ip_address = db.Column(db.String(50), nullable=True)
    data_geracao = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    filtros_json = db.Column(db.Text, nullable=True)
    qtd_registros_analisados = db.Column(db.Integer, default=0)
    qtd_pendencias_total = db.Column(db.Integer, default=0)
    qtd_criticas = db.Column(db.Integer, default=0)
    versao_normativa = db.Column(db.String(40), nullable=False, default="2026.2-RES17")
    resumo_json = db.Column(db.Text, nullable=True)
    observacoes = db.Column(db.Text, nullable=True)


