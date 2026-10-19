from http import cookies
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3


ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "public"
DB_PATH = ROOT / "studio_lr.sqlite3"
GALLERY_DIR = PUBLIC / "assets" / "galeria"
SERVICES_DIR = PUBLIC / "assets" / "servicos"
GALLERY_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]
MAX_GALLERY_UPLOAD_BYTES = 8 * 1024 * 1024
CATALOG_DEFAULTS = [
    {
        "key": "manicure-simples",
        "category": "Natural",
        "name": "Manicure simples",
        "price_cents": 2500,
        "duration_minutes": 45,
        "description": "Cuidado essencial para unhas naturais, com acabamento limpo e delicado.",
        "image": "/assets/servicos/manicure-simples.jpg",
    },
    {
        "key": "pedicure-simples",
        "category": "Natural",
        "name": "Pedicure simples",
        "price_cents": 2500,
        "duration_minutes": 45,
        "description": "Cuidado dos pés com acabamento confortável, bonito e bem feito.",
        "image": "/assets/servicos/pedicure-simples.jpg",
    },
    {
        "key": "manicure-pedicure",
        "category": "Natural",
        "name": "Manicure + Pedicure",
        "price_cents": 4500,
        "duration_minutes": 90,
        "description": "Combo completo para mãos e pés com praticidade e cuidado.",
        "image": "/assets/servicos/manicure-pedicure.jpg",
    },
    {
        "key": "francesinha",
        "category": "Natural",
        "name": "Francesinha",
        "price_cents": 3000,
        "duration_minutes": 60,
        "description": "Acabamento clássico e elegante para unhas naturais.",
        "image": "/assets/servicos/francesinha.jpg",
    },
    {
        "key": "esmaltacao-simples-mao",
        "category": "Natural",
        "name": "Esmaltação simples (mão)",
        "price_cents": 1500,
        "duration_minutes": 30,
        "description": "Esmaltação prática para renovar o visual das mãos.",
        "image": "/assets/servicos/esmaltacao-simples-mao.jpg",
    },
    {
        "key": "esmaltacao-gel-mao",
        "category": "Natural",
        "name": "Esmaltação em gel (mão)",
        "price_cents": 3000,
        "duration_minutes": 45,
        "description": "Brilho intenso e maior durabilidade para as unhas das mãos.",
        "image": "/assets/servicos/esmaltacao-gel-mao.jpg",
    },
    {
        "key": "esmaltacao-gel-pe",
        "category": "Natural",
        "name": "Esmaltação em gel (pé)",
        "price_cents": 4000,
        "duration_minutes": 45,
        "description": "Acabamento em gel nos pés com brilho e durabilidade.",
        "image": "/assets/servicos/esmaltacao-gel-pe.jpg",
    },
    {
        "key": "gel-tips",
        "category": "Alongamento",
        "name": "Gel na Tips",
        "price_cents": 10000,
        "duration_minutes": 120,
        "description": "Alongamento elegante com acabamento resistente e natural.",
        "image": "/assets/servicos/gel-tips.jpg",
    },
    {
        "key": "fibra-vidro",
        "category": "Alongamento",
        "name": "Fibra de Vidro",
        "price_cents": 15000,
        "duration_minutes": 150,
        "description": "Alongamento sofisticado com leveza, resistência e acabamento natural.",
        "image": "/assets/servicos/fibra-vidro.jpg",
    },
    {
        "key": "postica-soft-gel",
        "category": "Alongamento",
        "name": "Postiça soft gel",
        "price_cents": 6000,
        "duration_minutes": 90,
        "description": "Aplicação prática com acabamento bonito e confortável.",
        "image": "/assets/servicos/postica-soft-gel.jpg",
    },
    {
        "key": "postica",
        "category": "Alongamento",
        "name": "Postiça",
        "price_cents": 3500,
        "duration_minutes": 60,
        "description": "Opção rápida para unhas alongadas com visual delicado.",
        "image": "/assets/servicos/postica.jpg",
    },
    {
        "key": "gel-tips-extra-longa",
        "category": "Alongamento",
        "name": "Gel na tips extra longa",
        "price_cents": 12000,
        "duration_minutes": 150,
        "description": "Alongamento extra longo com estrutura reforçada e acabamento premium.",
        "image": "/assets/servicos/gel-tips-extra-longa.jpg",
    },
    {
        "key": "manutencao-gel-tips",
        "category": "Manutenção",
        "name": "Manutenção Gel na tips",
        "price_cents": 8500,
        "duration_minutes": 90,
        "description": "Manutenção para clientes que já fizeram Gel na Tips no Studio LR.",
        "existing_client_only": True,
        "image": "/assets/servicos/manutencao-gel-tips.jpg",
    },
    {
        "key": "manutencao-fibra",
        "category": "Manutenção",
        "name": "Manutenção Fibra",
        "price_cents": 11000,
        "duration_minutes": 120,
        "description": "Manutenção para clientes que já fizeram Fibra de Vidro no Studio LR.",
        "existing_client_only": True,
        "image": "/assets/servicos/manutencao-fibra.jpg",
    },
    {
        "key": "nail-art-elaborada",
        "category": "Extras",
        "name": "Nail art elaborada",
        "price_label": "a partir de R$ 10,00",
        "duration_label": "conforme desenho",
        "description": "Adicional cobrado conforme a dificuldade do desenho escolhido.",
        "bookable": False,
        "addon": True,
        "image": "/assets/servicos/nail-art.jpg",
    },
    {
        "key": "banho-gel",
        "category": "Extras",
        "name": "Banho de Gel",
        "price_cents": 6500,
        "duration_minutes": 75,
        "description": "Camada de gel para brilho, resistência e aspecto impecável.",
        "image": "/assets/servicos/banho-gel.jpg",
    },
    {
        "key": "blindagem",
        "category": "Extras",
        "name": "Blindagem",
        "price_cents": 4500,
        "duration_minutes": 60,
        "description": "Proteção para unhas naturais com acabamento delicado e resistente.",
        "image": "/assets/servicos/blindagem.jpg",
    },
    {
        "key": "reconstrucao-unha-pe",
        "category": "Extras",
        "name": "Reconstrução unha (Pé)",
        "price_cents": 6500,
        "duration_minutes": 60,
        "description": "Reconstrução cuidadosa para recuperar a estrutura da unha do pé.",
        "image": "/assets/servicos/reconstrucao-unha-pe.png",
    },
    {
        "key": "spa-pes",
        "category": "Extras",
        "name": "Spa dos pés",
        "price_cents": 6000,
        "duration_minutes": 60,
        "description": "Tratamento relaxante para pés mais macios, cuidados e bonitos.",
        "image": "/assets/servicos/spa-pes.png",
    },
    {
        "key": "remocao",
        "category": "Extras",
        "name": "Remoção",
        "price_cents": 3000,
        "duration_minutes": 45,
        "description": "Remoção técnica e cuidadosa para preservar a saúde das unhas.",
        "image": "/assets/servicos/remocao.png",
    },
]
CATALOG_DEFAULTS.extend(
    [
        {"key": "piercing-lobulo", "segment": "piercing", "category": "Orelha", "name": "Lóbulo", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração clássica no lóbulo, com posicionamento definido em avaliação.", "image": "/assets/servicos/piercing/lobulo.jpg", "icon": "◉"},
        {"key": "piercing-upper-lobe", "segment": "piercing", "category": "Orelha", "name": "Upper Lobe", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na parte superior do lóbulo para composições e projetos de orelha.", "image": "/assets/servicos/piercing/upper-lobe.jpg", "icon": "◉"},
        {"key": "piercing-helix", "segment": "piercing", "category": "Orelha", "name": "Helix", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na borda externa da cartilagem da orelha, sujeita à avaliação de anatomia.", "image": "/assets/servicos/piercing/helix.jpg", "icon": "◇"},
        {"key": "piercing-forward-helix", "segment": "piercing", "category": "Orelha", "name": "Forward Helix", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na cartilagem frontal superior da orelha, conforme anatomia individual.", "image": "/assets/servicos/piercing/forward-helix.jpg", "icon": "◇"},
        {"key": "piercing-flat", "segment": "piercing", "category": "Orelha", "name": "Flat", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na área plana da cartilagem superior da orelha.", "image": "/assets/servicos/piercing/flat.jpg", "icon": "◇"},
        {"key": "piercing-tragus", "segment": "piercing", "category": "Orelha", "name": "Tragus", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na pequena cartilagem diante do canal auditivo, após avaliação.", "image": "/assets/servicos/piercing/tragus.jpg", "icon": "◇"},
        {"key": "piercing-antitragus", "segment": "piercing", "category": "Orelha", "name": "Anti-tragus", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na cartilagem oposta ao tragus, dependente da anatomia.", "image": "/assets/servicos/piercing/anti-tragus.jpg", "icon": "◇"},
        {"key": "piercing-conch", "segment": "piercing", "category": "Orelha", "name": "Conch", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na região central da cartilagem da orelha.", "image": "/assets/servicos/piercing/conch.jpg", "icon": "◇"},
        {"key": "piercing-rook", "segment": "piercing", "category": "Orelha", "name": "Rook", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na dobra interna superior da cartilagem, sujeita à anatomia.", "image": "/assets/servicos/piercing/rook.jpg", "icon": "◇"},
        {"key": "piercing-daith", "segment": "piercing", "category": "Orelha", "name": "Daith", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na dobra interna próxima ao canal auditivo, após avaliação anatômica.", "image": "/assets/servicos/piercing/daith.jpg", "icon": "◇"},
        {"key": "piercing-snug", "segment": "piercing", "category": "Orelha", "name": "Snug", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração horizontal na dobra interna da cartilagem, dependente da anatomia.", "image": "/assets/servicos/piercing/snug.jpg", "icon": "◇"},
        {"key": "piercing-industrial", "segment": "piercing", "category": "Orelha", "name": "Industrial", "price_cents": 9000, "duration_minutes": 60, "description": "Duas perfurações conectadas por uma joia; exige avaliação cuidadosa da anatomia.", "image": "/assets/servicos/piercing/industrial.jpg", "icon": "◇"},
        {"key": "piercing-orbital", "segment": "piercing", "category": "Orelha", "name": "Orbital", "price_cents": 8000, "duration_minutes": 60, "description": "Duas perfurações conectadas pela mesma argola, com planejamento de posição.", "image": "/assets/servicos/piercing/orbital.jpg", "icon": "◇"},
        {"key": "piercing-nostril", "segment": "piercing", "category": "Face", "name": "Nostril", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração lateral da narina com marcação e joia adequadas à anatomia.", "image": "/assets/servicos/piercing/nostril.jpg", "icon": "✦"},
        {"key": "piercing-septo", "segment": "piercing", "category": "Face", "name": "Septo", "price_cents": 6000, "duration_minutes": 45, "description": "Perfuração do septo em ponto anatômico apropriado, confirmado em avaliação.", "image": "/assets/servicos/piercing/septo.jpg", "icon": "✦"},
        {"key": "piercing-sobrancelha", "segment": "piercing", "category": "Face", "name": "Sobrancelha", "price_cents": 5000, "duration_minutes": 45, "description": "Perfuração na região da sobrancelha, com avaliação de tecido e posicionamento.", "image": "/assets/servicos/piercing/sobrancelha.jpg", "icon": "✦"},
        {"key": "piercing-bridge", "segment": "piercing", "category": "Face", "name": "Bridge", "price_cents": 6000, "duration_minutes": 60, "description": "Perfuração horizontal na ponte nasal, disponível somente após avaliação anatômica.", "image": "/assets/servicos/piercing/bridge.jpg", "icon": "✦"},
        {"key": "piercing-labret", "segment": "piercing", "category": "Face", "name": "Labret ou Vertical Labret", "price_cents": 6000, "duration_minutes": 60, "description": "Perfuração na região do lábio; formato e posição são definidos na avaliação.", "image": "/assets/servicos/piercing/labret.jpg", "icon": "✦"},
        {"key": "piercing-medusa", "segment": "piercing", "category": "Face", "name": "Medusa / Philtrum", "price_cents": 6000, "duration_minutes": 60, "description": "Perfuração central acima do lábio superior, após avaliação profissional.", "image": "/assets/servicos/piercing/medusa.jpg", "icon": "✦"},
        {"key": "piercing-umbigo", "segment": "piercing", "category": "Corpo", "name": "Umbigo", "price_cents": 6000, "duration_minutes": 60, "description": "Perfuração corporal com posicionamento e joia definidos conforme a anatomia.", "image": "/assets/servicos/piercing/umbigo.jpg", "icon": "◆"},
        {"key": "piercing-mamilo", "segment": "piercing", "category": "Corpo", "name": "Mamilo", "price_cents": 7000, "duration_minutes": 60, "description": "Perfuração corporal realizada somente após avaliação, orientação e consentimento.", "image": "/assets/servicos/piercing/mamilo.jpg", "icon": "◆"},
        {"key": "piercing-surface", "segment": "piercing", "category": "Corpo", "name": "Surface", "price_cents": 15000, "duration_minutes": 60, "description": "Perfuração de superfície com análise prévia de tecido, posição e risco de migração.", "image": "/assets/servicos/piercing/surface.jpg", "icon": "◆"},
        {"key": "piercing-microdermal", "segment": "piercing", "category": "Corpo", "name": "Microdermal / Surface Anchor", "price_cents": 18000, "duration_minutes": 60, "description": "Âncora de ponto único, disponível apenas após avaliação técnica e de anatomia.", "image": "/assets/servicos/piercing/microdermal.jpg", "icon": "◆"},
        {"key": "piercing-avaliacao", "segment": "piercing", "category": "Avaliação", "name": "Outras perfurações", "price_cents": 5000, "duration_minutes": 45, "description": "Para projetos personalizados ou outras regiões. A disponibilidade é confirmada antes do procedimento.", "image": "/assets/servicos/piercing/avaliacao.jpg", "icon": "+"},
    ]
)
PUBLIC_REVIEWS = [
    {
        "name": "Naysa Pereira",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Excelente atendimento! Super indico. A Letícia foi super atenciosa, simpática e deixou minhas unhas lindas.",
    },
    {
        "name": "Daniela Reis",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Amei! Lugar aconchegante. Sempre tive dificuldade com o motor usado na unha em gel e a Letícia foi excelente.",
    },
    {
        "name": "Anna Ruffino",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Profissional excelente! O espaço é muito agradável, confortável e refrigerado. Com certeza voltarei.",
    },
    {
        "name": "Roberta Mendes",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Letícia é muito simpática e acolhedora. Foi minha primeira vez com ela e tenho certeza que vou voltar.",
    },
    {
        "name": "Juliana Diogo",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Experiência única! Espaço aconchegante, muito educada e gente fina.",
    },
    {
        "name": "Yasmin Azevedo",
        "rating": 5,
        "source": "Avaliação Google",
        "text": "Minhas unhas ficaram lindas! A profissional foi super atenciosa e cuidadosa durante todo o atendimento. Recomendo para todas.",
    },
]
CATALOG_SEED_VERSION = "2026-06-tabela-valores-v1"
AVAILABILITY_SEED_VERSION = "2026-08-fixed-daily-slots-v3"
DEFAULT_WEEKLY_SLOTS = ("08:00", "14:00", "19:30")
CONSENT_TERM_VERSION = "2026-08-v1"
MINOR_POLICY_VERSION = "2026-08-v1"
CONSENT_TERM_TEXT = """TERMO DE CONSENTIMENTO PARA BODY PIERCING

Identificação e procedimento
Declaro que os meus dados e, quando aplicável, os dados do responsável legal foram informados de forma verdadeira. Solicito voluntariamente a realização do procedimento de body piercing escolhido no agendamento, na região indicada, ciente de que a reserva não representa aprovação automática nem confirmação de que o procedimento será realizado.

Avaliação profissional
Compreendo que a realização, o posicionamento e a joia inicial dependem de avaliação profissional da anatomia e das condições locais no atendimento. A profissional poderá recusar o procedimento ou propor alteração de posição ou joia quando a anatomia não for adequada, houver contraindicação, documentação insuficiente, ausência do responsável legal exigido ou outra condição incompatível com um atendimento responsável.

Riscos e cicatrização
Fui informado(a) de que perfurações corporais modificam o tecido e podem apresentar sensibilidade, inchaço, sangramento, irritação, cicatrização prolongada, migração ou rejeição quando aplicável, formação de cicatriz e infecção. Cada organismo cicatriza de maneira própria e o aspecto externo pode melhorar antes de o interior estar completamente cicatrizado. Nenhum resultado ou prazo de cicatrização é garantido.

Cuidados posteriores
Recebi acesso às orientações gerais e específicas de cuidados pós-perfuração. Comprometo-me a manter as mãos limpas antes de tocar a região, evitar manipulação desnecessária e buscar orientação da profissional diante de dúvidas. Em caso de dor intensa ou crescente, calor excessivo, vermelhidão que se espalha, secreção purulenta, febre ou outros sinais preocupantes, procurarei avaliação de um profissional de saúde. Não retirarei a joia por conta própria diante de suspeita de infecção sem orientação profissional.

Autorização
Tive oportunidade de ler este termo e esclarecer dúvidas. Confirmo que compreendi as informações, a necessidade de avaliação presencial e os cuidados posteriores, e autorizo a realização do procedimento selecionado caso ele seja considerado adequado pela profissional no atendimento."""
MINOR_POLICY_TEXT = """Para procedimentos de body piercing em menores, é necessária autorização e presença do responsável legal, além da documentação exigida no atendimento. Os documentos originais do menor e do responsável legal poderão ser solicitados para conferência. A reserva permanece sujeita à avaliação profissional, à política do serviço escolhido e à conferência documental."""
AFTERCARE_GENERAL = {
    "intro": "Cada organismo possui seu próprio processo de cicatrização. Siga as orientações recebidas durante o atendimento e evite manipular desnecessariamente sua joia.",
    "hygiene": "Uma rotina delicada e consistente ajuda a evitar irritações durante a cicatrização.",
    "hygiene_hands": "Lave bem as mãos antes de tocar ou higienizar a perfuração.",
    "hygiene_saline": "Use solução salina estéril 0,9% apropriada para lavagem de feridas, sem aditivos.",
    "hygiene_jewelry": "Não gire, rode ou movimente a joia durante a limpeza ou cicatrização.",
    "hygiene_dry": "Quando necessário, seque delicadamente com material descartável limpo, sem atrito.",
    "avoid": "Evite álcool, água oxigenada, iodo, produtos agressivos, pomadas sem orientação, cosméticos sobre a perfuração, manipulação, girar a joia, atrito, pressão e limpeza excessiva. Não retire a joia por conta própria diante de suspeita de problema. Durante a cicatrização, evite submergir a região em piscinas, banheiras ou hidromassagens, lagos, rios e outras águas compartilhadas potencialmente contaminadas.",
    "normal": "Principalmente no início, podem ocorrer sensibilidade, leve inchaço, discreto sangramento, vermelhidão localizada e secreção clara ou esbranquiçada que forma pequenas crostas. A aparência isolada não permite diagnóstico pelo site.",
    "alert": "Se houver piora importante, dor intensa ou crescente, calor excessivo, vermelhidão que se espalha, secreção purulenta, febre ou outros sintomas preocupantes, procure avaliação de um profissional de saúde. Não retire a joia por conta própria diante de suspeita de infecção sem orientação profissional.",
}
AFTERCARE_SPECIFIC = {
    "lobulo": "Mantenha fronhas e roupas de cama limpas. Evite pressão direta e mantenha limpos objetos que encostem na região.",
    "cartilagem": "Evite dormir diretamente sobre a perfuração durante a cicatrização. Mantenha limpos telefone, fones, óculos, capacetes e outros objetos que possam encostar na orelha. Tenha cuidado com cabelo, roupas e acessórios.",
    "nostril": "Evite cosméticos, cremes e maquiagem diretamente sobre a perfuração. Tenha cuidado com toalhas, roupas e movimentos ao assoar o nariz.",
    "septo": "Evite movimentar ou esconder a joia repetidamente durante a cicatrização. Higienize as mãos antes de qualquer contato necessário com a região.",
    "sobrancelha": "Evite maquiagem e produtos de pele sobre a região, além de atrito com toalhas, roupas, capacetes ou acessórios.",
    "oral": "Mantenha a higiene oral conforme a orientação recebida no atendimento. Evite traumas, brincadeiras com a joia e contato desnecessário durante a cicatrização; alterações dentais ou gengivais exigem avaliação profissional.",
    "umbigo": "Evite roupas apertadas, cintos e atividades que provoquem pressão ou atrito repetido. Proteja a região de impactos sem abafá-la.",
    "mamilo": "Roupas limpas e confortáveis podem ajudar a proteger a região. Evite pressão, atrito e contato com fluidos corporais durante a cicatrização.",
    "surface": "Evite pressão, enroscos e cosméticos sobre a região. Perfurações de superfície podem apresentar migração ou rejeição e devem ser acompanhadas profissionalmente.",
    "microdermal": "Evite impactos, enroscos e cosméticos sobre a âncora. Mantenha a área sob observação e procure a profissional se houver mudança de posição ou irritação persistente.",
    "industrial": "Além dos cuidados de cartilagem, evite qualquer pressão que altere o ângulo das duas perfurações. Não troque a joia de conexão sem avaliação profissional.",
    "geral": "Siga os cuidados gerais e as orientações personalizadas recebidas no atendimento.",
}
PIERCING_AFTERCARE_CATEGORIES = {
    "piercing-lobulo": "lobulo", "piercing-upper-lobe": "lobulo",
    "piercing-helix": "cartilagem", "piercing-forward-helix": "cartilagem",
    "piercing-flat": "cartilagem", "piercing-tragus": "cartilagem",
    "piercing-antitragus": "cartilagem", "piercing-conch": "cartilagem",
    "piercing-rook": "cartilagem", "piercing-daith": "cartilagem",
    "piercing-snug": "cartilagem", "piercing-orbital": "cartilagem",
    "piercing-industrial": "industrial", "piercing-nostril": "nostril",
    "piercing-septo": "septo", "piercing-sobrancelha": "sobrancelha",
    "piercing-bridge": "surface", "piercing-labret": "oral",
    "piercing-medusa": "oral", "piercing-umbigo": "umbigo",
    "piercing-mamilo": "mamilo", "piercing-surface": "surface",
    "piercing-microdermal": "microdermal", "piercing-avaliacao": "geral",
}


def load_env():
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key.strip(), value)


load_env()

APP_ENV = os.environ.get("APP_ENV", "development")
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if APP_ENV == "production":
        raise RuntimeError("Configure SECRET_KEY no ambiente de produção.")
    SECRET_KEY = secrets.token_urlsafe(32)
WHATSAPP_NUMBER = os.environ.get("LETICIA_WHATSAPP", "")
INSTAGRAM_URL = os.environ.get("INSTAGRAM_URL", "")
INTEGRATION_TOKEN = os.environ.get("INTEGRATION_TOKEN", "").strip()
HOST = os.environ.get("HOST", "0.0.0.0" if APP_ENV == "production" else "127.0.0.1")
PORT = int(os.environ.get("PORT", "8000"))

CLOUD_ENV_MARKERS = (
    "RAILWAY_ENVIRONMENT_ID",
    "RAILWAY_PROJECT_ID",
    "RENDER",
    "DYNO",
    "K_SERVICE",
)


def persistent_database_required(environ=None):
    """Return True whenever the process is running as a production service."""
    environment = os.environ if environ is None else environ
    app_env = str(environment.get("APP_ENV", "development")).strip().lower()
    return app_env == "production" or any(environment.get(key) for key in CLOUD_ENV_MARKERS)


def validate_config():
    if not persistent_database_required():
        return
    required = {
        "ADMIN_PASSWORD": ADMIN_PASSWORD,
        "LETICIA_WHATSAPP": WHATSAPP_NUMBER,
        "INSTAGRAM_URL": INSTAGRAM_URL,
        "SECRET_KEY": SECRET_KEY,
        "DATABASE_URL": DATABASE_URL,
    }
    missing = [key for key, value in required.items() if not value]
    if missing:
        raise RuntimeError(f"Configure as variáveis de produção: {', '.join(missing)}")
    if not DATABASE_URL.startswith(("postgres://", "postgresql://")):
        raise RuntimeError(
            "DATABASE_URL precisa ser uma connection string PostgreSQL válida "
            "(postgres:// ou postgresql://)."
        )


class Database:
    def __init__(self, url=""):
        self.url = url
        self.kind = "postgres" if url.startswith(("postgres://", "postgresql://")) else "sqlite"
        self.driver = None

        # --- CORREÇÃO 1: avisar claramente qual banco está sendo usado, em vez
        # de cair silenciosamente para SQLite sem que ninguém perceba. ---
        if self.kind == "sqlite":
            if url:
                print(
                    "[AVISO] DATABASE_URL foi definido mas não começa com "
                    "'postgres://' ou 'postgresql://' — usando SQLite local "
                    f"em {DB_PATH}. Valor recebido (mascarado): "
                    f"{url[:12]}...{url[-6:] if len(url) > 18 else ''}"
                )
            else:
                print(
                    "[AVISO] DATABASE_URL não está definida — usando SQLite "
                    f"local em {DB_PATH}. Em produção (Render, Railway, etc.) "
                    "esse arquivo é apagado a cada redeploy/restart, então os "
                    "agendamentos salvos vão 'desaparecer'. Configure "
                    "DATABASE_URL nas variáveis de ambiente da hospedagem "
                    "para usar o Supabase de verdade."
                )
        else:
            masked = re.sub(r"://([^:]+):[^@]+@", r"://\1:****@", url)
            print(f"[INFO] Usando banco Postgres/Supabase: {masked}")

        if self.kind == "postgres":
            try:
                import psycopg

                self.driver = "psycopg"
                self.module = psycopg
            except ImportError:
                try:
                    import psycopg2
                    import psycopg2.extras

                    self.driver = "psycopg2"
                    self.module = psycopg2
                    self.extras = psycopg2.extras
                except ImportError as exc:
                    raise RuntimeError(
                        "DATABASE_URL foi definido, mas nenhum driver PostgreSQL está instalado. "
                        "Instale psycopg/psycopg2 para usar Supabase/PostgreSQL."
                    ) from exc

    def connect(self):
        if self.kind == "sqlite":
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            return conn
        if self.driver == "psycopg":
            # --- CORREÇÃO 2: prepare_threshold=None desativa prepared
            # statements no psycopg3. Isso é obrigatório quando a
            # DATABASE_URL usa o "Transaction Pooler" do Supabase (porta
            # 6543/pgbouncer), que não suporta prepared statements —
            # sem isso, os INSERTs podem falhar de forma silenciosa ou
            # intermitente. Também é seguro deixar com o Session
            # Pooler/conexão direta. ---
            return self.module.connect(
                self.url,
                row_factory=self.module.rows.dict_row,
                prepare_threshold=None,
            )
        return self.module.connect(self.url, cursor_factory=self.extras.RealDictCursor)

    def sql(self, statement):
        if self.kind == "postgres":
            return statement.replace("?", "%s")
        return statement

    def schema(self):
        if self.kind == "postgres":
            return """
        CREATE TABLE IF NOT EXISTS services (
            id SERIAL PRIMARY KEY,
            catalog_key TEXT UNIQUE,
            name TEXT NOT NULL UNIQUE,
            price_cents INTEGER NOT NULL,
            duration_minutes INTEGER NOT NULL DEFAULT 90,
            description TEXT NOT NULL DEFAULT '',
            active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS clients (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                neighborhood TEXT NOT NULL DEFAULT '',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS appointments (
                id SERIAL PRIMARY KEY,
                service_id INTEGER NOT NULL REFERENCES services(id),
                client_id INTEGER NOT NULL REFERENCES clients(id),
                appointment_date TEXT NOT NULL,
                appointment_time TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                charged_price_cents INTEGER,
                source TEXT NOT NULL DEFAULT 'site',
                status TEXT NOT NULL DEFAULT 'Pendente'
                    CHECK(status IN ('Pendente', 'Confirmado', 'Cancelado', 'Concluído')),
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS weekly_hours (
                id SERIAL PRIMARY KEY,
                weekday INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                slot_minutes INTEGER NOT NULL DEFAULT 90,
                active INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS blocked_days (
                id SERIAL PRIMARY KEY,
                block_date TEXT NOT NULL UNIQUE,
                reason TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS extra_slots (
                id SERIAL PRIMARY KEY,
                slot_date TEXT NOT NULL,
                slot_time TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                UNIQUE(slot_date, slot_time)
            );
            CREATE TABLE IF NOT EXISTS blocked_slots (
                id SERIAL PRIMARY KEY,
                slot_date TEXT NOT NULL,
                slot_time TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                UNIQUE(slot_date, slot_time)
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL DEFAULT '',
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS reschedule_requests (
                id SERIAL PRIMARY KEY,
                appointment_id INTEGER NOT NULL REFERENCES appointments(id),
                client_id INTEGER NOT NULL REFERENCES clients(id),
                requested_date TEXT NOT NULL DEFAULT '',
                requested_time TEXT NOT NULL DEFAULT '',
                message TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pendente'
                    CHECK(status IN ('Pendente', 'Resolvida', 'Cancelada')),
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS appointment_services (
                appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
                service_id INTEGER NOT NULL REFERENCES services(id),
                position INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (appointment_id, service_id)
            );
            CREATE TABLE IF NOT EXISTS integration_keys (
                idempotency_key TEXT PRIMARY KEY,
                operation TEXT NOT NULL,
                appointment_id INTEGER REFERENCES appointments(id),
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            """
        return """
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            catalog_key TEXT UNIQUE,
            name TEXT NOT NULL UNIQUE,
            price_cents INTEGER NOT NULL,
            duration_minutes INTEGER NOT NULL DEFAULT 90,
            description TEXT NOT NULL DEFAULT '',
            active INTEGER NOT NULL DEFAULT 1,
            minor_policy TEXT NOT NULL DEFAULT 'not_applicable',
            aftercare_category TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            neighborhood TEXT NOT NULL DEFAULT '',
            birth_date TEXT NOT NULL DEFAULT '',
            portal_token_hash TEXT NOT NULL DEFAULT '',
            portal_token_created_at TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(phone)
        );
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_id INTEGER NOT NULL REFERENCES services(id),
            client_id INTEGER NOT NULL REFERENCES clients(id),
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            charged_price_cents INTEGER,
            source TEXT NOT NULL DEFAULT 'site',
            status TEXT NOT NULL DEFAULT 'Pendente'
                CHECK(status IN ('Pendente', 'Confirmado', 'Cancelado', 'Concluído')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS weekly_hours (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            weekday INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            slot_minutes INTEGER NOT NULL DEFAULT 90,
            active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS blocked_days (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            block_date TEXT NOT NULL UNIQUE,
            reason TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS extra_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_date TEXT NOT NULL,
            slot_time TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            UNIQUE(slot_date, slot_time)
        );
        CREATE TABLE IF NOT EXISTS blocked_slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_date TEXT NOT NULL,
            slot_time TEXT NOT NULL,
            reason TEXT NOT NULL DEFAULT '',
            UNIQUE(slot_date, slot_time)
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS reschedule_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL REFERENCES appointments(id),
            client_id INTEGER NOT NULL REFERENCES clients(id),
            requested_date TEXT NOT NULL DEFAULT '',
            requested_time TEXT NOT NULL DEFAULT '',
            message TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Pendente'
                CHECK(status IN ('Pendente', 'Resolvida', 'Cancelada')),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS appointment_services (
            appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
            service_id INTEGER NOT NULL REFERENCES services(id),
            position INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (appointment_id, service_id)
        );
        CREATE TABLE IF NOT EXISTS integration_keys (
            idempotency_key TEXT PRIMARY KEY,
            operation TEXT NOT NULL,
            appointment_id INTEGER REFERENCES appointments(id),
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS piercing_consents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
            client_id INTEGER NOT NULL REFERENCES clients(id),
            client_name TEXT NOT NULL,
            client_birth_date TEXT NOT NULL,
            client_age INTEGER NOT NULL,
            is_minor INTEGER NOT NULL DEFAULT 0,
            service_id INTEGER NOT NULL REFERENCES services(id),
            service_name TEXT NOT NULL,
            service_key TEXT NOT NULL,
            term_version TEXT NOT NULL,
            term_content TEXT NOT NULL,
            term_hash TEXT NOT NULL,
            minor_policy_version TEXT NOT NULL DEFAULT '',
            minor_policy_content TEXT NOT NULL DEFAULT '',
            guardian_name TEXT NOT NULL DEFAULT '',
            guardian_cpf TEXT NOT NULL DEFAULT '',
            guardian_birth_date TEXT NOT NULL DEFAULT '',
            guardian_phone TEXT NOT NULL DEFAULT '',
            guardian_relationship TEXT NOT NULL DEFAULT '',
            accepted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'Aceito',
            ip_address TEXT NOT NULL DEFAULT '',
            user_agent TEXT NOT NULL DEFAULT '',
            receipt_code TEXT NOT NULL DEFAULT '',
            term_accepted INTEGER NOT NULL DEFAULT 1,
            truth_confirmed INTEGER NOT NULL DEFAULT 1,
            anatomy_confirmed INTEGER NOT NULL DEFAULT 1,
            guardian_authorization INTEGER NOT NULL DEFAULT 0,
            acceptance_method TEXT NOT NULL DEFAULT 'web_checkbox',
            evidence_payload TEXT NOT NULL DEFAULT '',
            evidence_hash TEXT NOT NULL DEFAULT '',
            evidence_signature TEXT NOT NULL DEFAULT ''
        );
        """


database = Database(DATABASE_URL)


def db():
    return database.connect()


def execute(conn, statement, params=()):
    sql = database.sql(statement)
    if hasattr(conn, "execute"):
        return conn.execute(sql, params)
    cursor = conn.cursor()
    cursor.execute(sql, params)
    return cursor


def row_dict(row):
    return dict(row) if row else None


def rows_dict(rows):
    return [dict(row) for row in rows]


def admin_log(message):
    print(f"[admin] {dt.datetime.now().isoformat(timespec='seconds')} {message}")


def gallery_path(index):
    for extension in GALLERY_EXTENSIONS:
        candidate = GALLERY_DIR / f"galeria-{index:02d}{extension}"
        if candidate.exists():
            return candidate
    return GALLERY_DIR / f"galeria-{index:02d}.jpg"


def optimized_gallery_path(index, thumbnail=False):
    original = gallery_path(index)
    folder = PUBLIC / "assets" / "optimized" / "galeria"
    if thumbnail:
        folder = folder / "thumbs"
    candidate = folder / f"galeria-{index:02d}.jpg"
    if candidate.exists() and original.exists() and candidate.stat().st_mtime >= original.stat().st_mtime:
        return candidate
    return original


def optimized_asset_path(public_path):
    parsed = urlparse(str(public_path or ""))
    clean_path = parsed.path
    if not clean_path.startswith("/assets/"):
        return public_path
    source = PUBLIC / clean_path.lstrip("/")
    optimized = PUBLIC / "assets" / "optimized" / Path(clean_path).relative_to("/assets")
    if optimized.suffix.lower() != ".jpg":
        optimized = optimized.with_suffix(".jpg")
    if optimized.exists() and source.exists() and optimized.stat().st_mtime >= source.stat().st_mtime:
        return f"/{optimized.relative_to(PUBLIC).as_posix()}"
    return clean_path if parsed.query else public_path


def gallery_url(path):
    relative = path.relative_to(PUBLIC)
    version = int(path.stat().st_mtime) if path.exists() else 0
    return f"/{relative.as_posix()}?v={version}"


def asset_url(path):
    relative = path.relative_to(PUBLIC)
    version = int(path.stat().st_mtime) if path.exists() else 0
    return f"/{relative.as_posix()}?v={version}"


def public_gallery():
    items = []
    for index in range(1, 19):
        path = gallery_path(index)
        optimized_path = optimized_gallery_path(index)
        thumb_path = optimized_gallery_path(index, thumbnail=True)
        items.append(
            {
                "index": index,
                "src": gallery_url(thumb_path),
                "thumb_src": gallery_url(thumb_path),
                "full_src": gallery_url(optimized_path),
                "original_src": gallery_url(path),
                "alt": f"Trabalho Studio LR {index:02d}",
                "caption": f"Studio LR {index:02d}",
            }
        )
    return items


def schema_statements(script):
    return [statement.strip() for statement in script.split(";") if statement.strip()]


def run_migrations(conn):
    if database.kind == "sqlite":
        service_columns = {
            row["name"]
            for row in execute(conn, "PRAGMA table_info(services)").fetchall()
        }
        if "catalog_key" not in service_columns:
            execute(conn, "ALTER TABLE services ADD COLUMN catalog_key TEXT")
        if "minor_policy" not in service_columns:
            execute(conn, "ALTER TABLE services ADD COLUMN minor_policy TEXT NOT NULL DEFAULT 'not_applicable'")
        if "aftercare_category" not in service_columns:
            execute(conn, "ALTER TABLE services ADD COLUMN aftercare_category TEXT NOT NULL DEFAULT ''")
        execute(conn, "CREATE UNIQUE INDEX IF NOT EXISTS idx_services_catalog_key ON services(catalog_key)")
        client_columns = {
            row["name"]
            for row in execute(conn, "PRAGMA table_info(clients)").fetchall()
        }
        if "neighborhood" not in client_columns:
            execute(conn, "ALTER TABLE clients ADD COLUMN neighborhood TEXT NOT NULL DEFAULT ''")
        if "birth_date" not in client_columns:
            execute(conn, "ALTER TABLE clients ADD COLUMN birth_date TEXT NOT NULL DEFAULT ''")
        if "portal_token_hash" not in client_columns:
            execute(conn, "ALTER TABLE clients ADD COLUMN portal_token_hash TEXT NOT NULL DEFAULT ''")
        if "portal_token_created_at" not in client_columns:
            execute(conn, "ALTER TABLE clients ADD COLUMN portal_token_created_at TEXT NOT NULL DEFAULT ''")
        appointment_columns = {
            row["name"]
            for row in execute(conn, "PRAGMA table_info(appointments)").fetchall()
        }
        if "source" not in appointment_columns:
            execute(conn, "ALTER TABLE appointments ADD COLUMN source TEXT NOT NULL DEFAULT 'site'")
        if "charged_price_cents" not in appointment_columns:
            execute(conn, "ALTER TABLE appointments ADD COLUMN charged_price_cents INTEGER")
        execute(
            conn,
            """
            UPDATE appointments
            SET charged_price_cents = (
                SELECT price_cents FROM services WHERE services.id = appointments.service_id
            )
            WHERE charged_price_cents IS NULL
            """,
        )
        execute(
            conn,
            """
            CREATE TABLE IF NOT EXISTS integration_keys (
                idempotency_key TEXT PRIMARY KEY,
                operation TEXT NOT NULL,
                appointment_id INTEGER REFERENCES appointments(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """,
        )
        execute(
            conn,
            """
            CREATE TABLE IF NOT EXISTS blocked_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slot_date TEXT NOT NULL,
                slot_time TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                UNIQUE(slot_date, slot_time)
            )
            """,
        )
        execute(
            conn,
            """
            CREATE TABLE IF NOT EXISTS piercing_consents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                appointment_id INTEGER NOT NULL UNIQUE REFERENCES appointments(id),
                client_id INTEGER NOT NULL REFERENCES clients(id),
                client_name TEXT NOT NULL,
                client_birth_date TEXT NOT NULL,
                client_age INTEGER NOT NULL,
                is_minor INTEGER NOT NULL DEFAULT 0,
                service_id INTEGER NOT NULL REFERENCES services(id),
                service_name TEXT NOT NULL,
                service_key TEXT NOT NULL,
                term_version TEXT NOT NULL,
                term_content TEXT NOT NULL,
                term_hash TEXT NOT NULL,
                minor_policy_version TEXT NOT NULL DEFAULT '',
                minor_policy_content TEXT NOT NULL DEFAULT '',
                guardian_name TEXT NOT NULL DEFAULT '',
                guardian_cpf TEXT NOT NULL DEFAULT '',
                guardian_birth_date TEXT NOT NULL DEFAULT '',
                guardian_phone TEXT NOT NULL DEFAULT '',
                guardian_relationship TEXT NOT NULL DEFAULT '',
                accepted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL DEFAULT 'Aceito',
                ip_address TEXT NOT NULL DEFAULT '',
                user_agent TEXT NOT NULL DEFAULT ''
            )
            """,
        )
        consent_columns = {
            row["name"]
            for row in execute(conn, "PRAGMA table_info(piercing_consents)").fetchall()
        }
        consent_additions = {
            "receipt_code": "TEXT NOT NULL DEFAULT ''",
            "term_accepted": "INTEGER NOT NULL DEFAULT 1",
            "truth_confirmed": "INTEGER NOT NULL DEFAULT 1",
            "anatomy_confirmed": "INTEGER NOT NULL DEFAULT 1",
            "guardian_authorization": "INTEGER NOT NULL DEFAULT 0",
            "acceptance_method": "TEXT NOT NULL DEFAULT 'web_checkbox'",
            "evidence_payload": "TEXT NOT NULL DEFAULT ''",
            "evidence_hash": "TEXT NOT NULL DEFAULT ''",
            "evidence_signature": "TEXT NOT NULL DEFAULT ''",
        }
        for column, definition in consent_additions.items():
            if column not in consent_columns:
                execute(conn, f"ALTER TABLE piercing_consents ADD COLUMN {column} {definition}")
        execute(
            conn,
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_piercing_consents_receipt_code "
            "ON piercing_consents(receipt_code) WHERE receipt_code != ''",
        )
        execute(
            conn,
            """
            CREATE TABLE IF NOT EXISTS appointment_services (
                appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
                service_id INTEGER NOT NULL REFERENCES services(id),
                position INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (appointment_id, service_id)
            )
            """,
        )
        execute(
            conn,
            """
            INSERT OR IGNORE INTO appointment_services (appointment_id, service_id, position)
            SELECT id, service_id, 0 FROM appointments
            """,
        )
        execute(
            conn,
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_active_start "
            "ON appointments(appointment_date, appointment_time) WHERE status != 'Cancelado'",
        )
        return

    with conn.cursor() as cursor:
        cursor.execute("ALTER TABLE services ADD COLUMN IF NOT EXISTS catalog_key TEXT")
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_services_catalog_key ON services(catalog_key)")
        cursor.execute("ALTER TABLE clients ADD COLUMN IF NOT EXISTS neighborhood TEXT NOT NULL DEFAULT ''")
        cursor.execute("ALTER TABLE appointments ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT 'site'")
        cursor.execute("ALTER TABLE appointments ADD COLUMN IF NOT EXISTS charged_price_cents INTEGER")
        cursor.execute(
            """
            UPDATE appointments AS a
            SET charged_price_cents = s.price_cents
            FROM services AS s
            WHERE a.service_id = s.id AND a.charged_price_cents IS NULL
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS blocked_slots (
                id SERIAL PRIMARY KEY,
                slot_date TEXT NOT NULL,
                slot_time TEXT NOT NULL,
                reason TEXT NOT NULL DEFAULT '',
                UNIQUE(slot_date, slot_time)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS appointment_services (
                appointment_id INTEGER NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
                service_id INTEGER NOT NULL REFERENCES services(id),
                position INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (appointment_id, service_id)
            )
            """
        )
        cursor.execute(
            """
            INSERT INTO appointment_services (appointment_id, service_id, position)
            SELECT id, service_id, 0 FROM appointments
            ON CONFLICT (appointment_id, service_id) DO NOTHING
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS integration_keys (
                idempotency_key TEXT PRIMARY KEY,
                operation TEXT NOT NULL,
                appointment_id INTEGER REFERENCES appointments(id),
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_appointments_active_start "
            "ON appointments(appointment_date, appointment_time) WHERE status <> 'Cancelado'"
        )


def validate_body_piercing_schema(conn):
    """Fail closed in PostgreSQL until the reviewed additive migration is applied."""
    if database.kind != "postgres":
        return
    required_columns = {
        "services": {"minor_policy", "aftercare_category"},
        "clients": {"birth_date", "portal_token_hash", "portal_token_created_at"},
        "piercing_consents": {
            "receipt_code", "term_accepted", "truth_confirmed", "anatomy_confirmed",
            "guardian_authorization", "acceptance_method", "evidence_payload",
            "evidence_hash", "evidence_signature",
        },
    }
    rows = execute(
        conn,
        """
        SELECT table_name, column_name
        FROM information_schema.columns
        WHERE table_schema = current_schema()
          AND table_name IN ('services', 'clients', 'piercing_consents')
        """,
    ).fetchall()
    available = {}
    for row in rows:
        available.setdefault(row["table_name"], set()).add(row["column_name"])
    missing = [
        f"{table}.{column}"
        for table, columns in required_columns.items()
        for column in sorted(columns - available.get(table, set()))
    ]
    consent_table = execute(
        conn,
        "SELECT to_regclass(current_schema() || '.piercing_consents') AS table_name",
    ).fetchone()
    if not consent_table or not consent_table["table_name"]:
        missing.append("piercing_consents")
    if missing:
        raise RuntimeError(
            "Schema de Body Piercing ainda não aplicado no PostgreSQL/Supabase. "
            "Execute manualmente migrations/20260811_body_piercing.sql e "
            "migrations/20260812_consent_evidence.sql antes do deploy. "
            f"Itens ausentes: {', '.join(missing)}"
        )


def bookable_catalog_items():
    return [item for item in CATALOG_DEFAULTS if item.get("bookable", True)]


def sync_catalog_services(conn):
    current_seed = setting_value(conn, "catalog_seed_version", "")
    force_update = current_seed != CATALOG_SEED_VERSION
    legacy_names = {
        "gel-tips": ["Gel na Tips"],
        "manutencao-gel-tips": ["Manutenção"],
        "banho-gel": ["Banho de Gel"],
        "blindagem": ["Blindagem"],
    }

    for item in bookable_catalog_items():
        existing = execute(
            conn,
            "SELECT id FROM services WHERE catalog_key = ?",
            (item["key"],),
        ).fetchone()
        if not existing and force_update:
            for legacy_name in legacy_names.get(item["key"], [item["name"]]):
                existing = execute(
                    conn,
                    "SELECT id FROM services WHERE name = ?",
                    (legacy_name,),
                ).fetchone()
                if existing:
                    break

        if existing:
            if force_update:
                execute(
                    conn,
                    """
                    UPDATE services
                    SET catalog_key = ?, name = ?, price_cents = ?, duration_minutes = ?, description = ?, active = 1
                    WHERE id = ?
                    """,
                    (
                        item["key"],
                        item["name"],
                        item["price_cents"],
                        item["duration_minutes"],
                        item["description"],
                        existing["id"],
                    ),
                )
            continue

        execute(
            conn,
            """
            INSERT INTO services (catalog_key, name, price_cents, duration_minutes, description, active)
            VALUES (?, ?, ?, ?, ?, 1)
            ON CONFLICT(name) DO NOTHING
            """,
            (
                item["key"],
                item["name"],
                item["price_cents"],
                item["duration_minutes"],
                item["description"],
            ),
        )

    # A primeira tabela de piercing foi publicada sem preço enquanto os valores
    # eram definidos. Atualiza somente esses registros ainda zerados e preserva
    # qualquer preço personalizado salvo depois no administrativo.
    execute(
        conn,
        """
        UPDATE services
        SET price_cents = CASE catalog_key
            WHEN 'piercing-industrial' THEN 9000
            WHEN 'piercing-orbital' THEN 8000
            WHEN 'piercing-septo' THEN 6000
            WHEN 'piercing-bridge' THEN 6000
            WHEN 'piercing-labret' THEN 6000
            WHEN 'piercing-medusa' THEN 6000
            WHEN 'piercing-umbigo' THEN 6000
            WHEN 'piercing-mamilo' THEN 7000
            WHEN 'piercing-surface' THEN 15000
            WHEN 'piercing-microdermal' THEN 18000
            ELSE 5000
        END
        WHERE catalog_key LIKE ? AND price_cents = 0
        """,
        ("piercing-%",),
    )

    for service_key, category in PIERCING_AFTERCARE_CATEGORIES.items():
        initial_policy = "adult_only" if service_key == "piercing-mamilo" else "guardian_required"
        execute(
            conn,
            """
            UPDATE services
            SET minor_policy = CASE WHEN minor_policy = 'not_applicable' THEN ? ELSE minor_policy END,
                aftercare_category = CASE WHEN aftercare_category = '' THEN ? ELSE aftercare_category END
            WHERE catalog_key = ?
            """,
            (initial_policy, category, service_key),
        )
    if force_update:
        set_setting_value(conn, "catalog_seed_version", CATALOG_SEED_VERSION)


def init_db():
    conn = db()
    if database.kind == "sqlite":
        conn.executescript(database.schema())
    else:
        with conn.cursor() as cursor:
            for statement in schema_statements(database.schema()):
                cursor.execute(statement)
    run_migrations(conn)
    validate_body_piercing_schema(conn)

    settings = [
        ("studio_name", "Studio LR"),
        ("instagram_url", INSTAGRAM_URL),
        ("whatsapp_number", WHATSAPP_NUMBER),
        ("piercing_term_version", CONSENT_TERM_VERSION),
        ("piercing_term_content", CONSENT_TERM_TEXT),
        ("minor_policy_version", MINOR_POLICY_VERSION),
        ("minor_policy_content", MINOR_POLICY_TEXT),
        ("piercing_minimum_age", "0"),
        ("minor_document_check", "true"),
        ("aftercare_general", json.dumps(AFTERCARE_GENERAL, ensure_ascii=False)),
        ("aftercare_specific", json.dumps(AFTERCARE_SPECIFIC, ensure_ascii=False)),
    ]
    for setting in settings:
        execute(
            conn,
            """
            INSERT INTO settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO NOTHING
            """,
            setting,
        )
    if setting_value(conn, "availability_seed_version") != AVAILABILITY_SEED_VERSION:
        # Keep three editable rows per working day in the admin. Public
        # availability is also restricted to these exact times in slots_for(),
        # so legacy hourly ranges can never leak into the booking form.
        execute(conn, "DELETE FROM weekly_hours")
        for weekday in range(0, 6):
            for start_time in DEFAULT_WEEKLY_SLOTS:
                execute(
                    conn,
                    """
                    INSERT INTO weekly_hours (weekday, start_time, end_time, slot_minutes, active)
                    VALUES (?, ?, ?, ?, 1)
                    """,
                    (weekday, start_time, "23:59", 1440),
                )
        set_setting_value(conn, "availability_seed_version", AVAILABILITY_SEED_VERSION)
    sync_catalog_services(conn)
    conn.commit()
    conn.close()


def public_services():
    conn = db()
    rows = execute(conn, "SELECT * FROM services WHERE active = 1 ORDER BY id").fetchall()
    conn.close()
    services = rows_dict(rows)
    for service in services:
        service["price_label"] = price_label(service["price_cents"])
    return services


def setting_value(conn, key, default=""):
    row = execute(conn, "SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting_value(conn, key, value):
    execute(
        conn,
        """
        INSERT INTO settings (key, value)
        VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
        """,
        (key, value),
    )


def catalog_overrides(conn):
    raw_value = setting_value(conn, "catalog_overrides", "{}")
    try:
        value = json.loads(raw_value)
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def price_cents_from_label(value):
    text = str(value or "").strip()
    cleaned = re.sub(r"[^\d,\.]", "", text)
    if "," in cleaned:
        normalized = cleaned.replace(".", "").replace(",", ".")
    elif cleaned.count(".") == 1 and len(cleaned.rsplit(".", 1)[1]) <= 2:
        normalized = cleaned
    else:
        normalized = cleaned.replace(".", "")
    if not normalized:
        return None
    try:
        cents = int(round(float(normalized) * 100))
        return cents if cents >= 0 else None
    except ValueError:
        return None


def public_catalog():
    conn = db()
    services = {
        row["catalog_key"]: dict(row)
        for row in execute(
            conn,
            "SELECT * FROM services WHERE active = 1 AND catalog_key IS NOT NULL ORDER BY id",
        ).fetchall()
    }
    overrides = catalog_overrides(conn)
    conn.close()

    catalog = []
    for default in CATALOG_DEFAULTS:
        item = dict(default)
        service = services.get(item["key"]) if item.get("bookable", True) else None
        if item.get("bookable", True) and not service:
            continue
        if service:
            item.update(
                {
                    "service_id": service["id"],
                    "name": service["name"],
                    "price_label": "Valor sob consulta" if item.get("segment") == "piercing" and int(service["price_cents"]) == 0 else price_label(service["price_cents"]),
                    "duration_label": f"{service['duration_minutes']} min",
                    "description": service["description"],
                    "price_cents": service["price_cents"],
                    "minor_policy": service.get("minor_policy", "not_applicable"),
                    "aftercare_category": service.get("aftercare_category", ""),
                }
            )
        custom = overrides.get(item["key"], {})
        if isinstance(custom, dict):
            item.update(
                {
                    key: value
                    for key, value in custom.items()
                    if key in ["name", "price_label", "duration_label", "image", "icon", "category", "description"]
                }
            )
        if item.get("image") and str(item["image"]).startswith("/assets/"):
            item["image"] = optimized_asset_path(item["image"])
        item.setdefault("bookable", True)
        catalog.append(item)
    return catalog


def admin_catalog():
    conn = db()
    services = {
        row["catalog_key"]: dict(row)
        for row in execute(
            conn,
            "SELECT * FROM services WHERE catalog_key IS NOT NULL ORDER BY id",
        ).fetchall()
    }
    overrides = catalog_overrides(conn)
    conn.close()

    catalog = []
    for default in CATALOG_DEFAULTS:
        item = dict(default)
        service = services.get(item["key"]) if item.get("bookable", True) else None
        if service:
            item.update(
                {
                    "service_id": service["id"],
                    "name": service["name"],
                    "price_label": price_label(service["price_cents"]),
                    "duration_label": f"{service['duration_minutes']} min",
                    "description": service["description"],
                    "price_cents": service["price_cents"],
                    "duration_minutes": service["duration_minutes"],
                    "active": bool(service["active"]),
                    "minor_policy": service.get("minor_policy", "not_applicable"),
                    "aftercare_category": service.get("aftercare_category", ""),
                }
            )
        custom = overrides.get(item["key"], {})
        if isinstance(custom, dict):
            item.update(
                {
                    key: value
                    for key, value in custom.items()
                    if key in ["name", "price_label", "duration_label", "image", "icon", "category", "description"]
                }
            )
        if item.get("image") and str(item["image"]).startswith("/assets/"):
            item["image"] = optimized_asset_path(item["image"])
        item.setdefault("bookable", True)
        item.setdefault("active", bool(service) if item.get("bookable", True) else True)
        catalog.append(item)
    return catalog


def admin_services():
    conn = db()
    rows = execute(conn, "SELECT * FROM services ORDER BY id").fetchall()
    conn.close()
    services = rows_dict(rows)
    for service in services:
        service["price_label"] = price_label(service["price_cents"])
    return services


def clients_summary():
    conn = db()
    rows = execute(
        conn,
        """
        SELECT
            c.id, c.name, c.phone, c.neighborhood, c.created_at, c.portal_token_hash,
            COUNT(a.id) AS appointments_total,
            SUM(CASE WHEN a.status = 'Concluído' THEN 1 ELSE 0 END) AS visits,
            MAX(CASE WHEN a.status = 'Concluído' THEN a.appointment_date ELSE NULL END) AS last_visit,
            MIN(CASE
                WHEN a.status != 'Cancelado'
                 AND (a.appointment_date > ? OR (a.appointment_date = ? AND a.appointment_time >= ?))
                THEN a.appointment_date || ' ' || a.appointment_time
                ELSE NULL
            END) AS next_visit,
            COALESCE(SUM(CASE WHEN a.status = 'Concluído' THEN COALESCE(a.charged_price_cents, s.price_cents) ELSE 0 END), 0) AS total_spent
        FROM clients c
        LEFT JOIN appointments a ON a.client_id = c.id
        LEFT JOIN services s ON s.id = a.service_id
        GROUP BY c.id, c.name, c.phone, c.neighborhood, c.created_at, c.portal_token_hash
        ORDER BY c.name
        """,
        (dt.date.today().isoformat(), dt.date.today().isoformat(), dt.datetime.now().strftime("%H:%M")),
    ).fetchall()
    conn.close()
    clients = rows_dict(rows)
    for client in clients:
        client["total_spent_label"] = price_label(client["total_spent"])
        client["portal_protected"] = bool(client.pop("portal_token_hash", ""))
    return clients


def finance_totals(conn, start_date, end_date):
    row = execute(
        conn,
        """
        SELECT
            COALESCE(SUM(CASE WHEN a.status IN ('Pendente', 'Confirmado') THEN COALESCE(a.charged_price_cents, s.price_cents) ELSE 0 END), 0) AS forecast,
            COALESCE(SUM(CASE WHEN a.status = 'Concluído' THEN COALESCE(a.charged_price_cents, s.price_cents) ELSE 0 END), 0) AS realized
        FROM appointments a
        JOIN services s ON s.id = a.service_id
        WHERE a.appointment_date >= ? AND a.appointment_date <= ?
        """,
        (start_date, end_date),
    ).fetchone()
    return {
        "forecast_cents": row["forecast"],
        "forecast_label": price_label(row["forecast"]),
        "realized_cents": row["realized"],
        "realized_label": price_label(row["realized"]),
    }


def sales_summary(conn, start_date, end_date, status_filter="", source_filter="", service_filter="", search_filter=""):
    filters = ["a.appointment_date >= ?", "a.appointment_date <= ?"]
    params = [start_date, end_date]
    if status_filter:
        filters.append("a.status = ?")
        params.append(status_filter)
    if source_filter:
        if source_filter not in ("site", "admin"):
            raise ValueError("Origem inválida.")
        filters.append("a.source = ?")
        params.append(source_filter)
    if service_filter:
        try:
            service_id = int(service_filter)
        except ValueError:
            raise ValueError("Serviço inválido.")
        filters.append("a.service_id = ?")
        params.append(service_id)
    if search_filter:
        like_value = f"%{search_filter}%"
        filters.append("(c.name LIKE ? OR c.phone LIKE ?)")
        params.extend([like_value, like_value])

    where_sql = " AND ".join(filters)
    rows = execute(
        conn,
        f"""
        SELECT
            a.id, a.appointment_date, a.appointment_time, a.status, a.source,
            c.name AS client_name, c.phone AS client_phone,
            s.name AS service_name, COALESCE(a.charged_price_cents, s.price_cents) AS price_cents,
            s.price_cents AS catalog_price_cents
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        JOIN services s ON s.id = a.service_id
        WHERE {where_sql}
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
        """,
        tuple(params),
    ).fetchall()
    sales = rows_dict(rows)
    realized_cents = 0
    forecast_cents = 0
    completed_count = 0
    site_count = 0
    admin_count = 0
    for sale in sales:
        sale["price_label"] = price_label(sale["price_cents"])
        sale["catalog_price_label"] = price_label(sale["catalog_price_cents"])
        sale["price_adjusted"] = int(sale["price_cents"]) != int(sale["catalog_price_cents"])
        sale["source_label"] = "Site" if sale.get("source") == "site" else "Manual"
        if sale.get("source") == "site":
            site_count += 1
        else:
            admin_count += 1
        if sale["status"] == "Concluído":
            completed_count += 1
            realized_cents += int(sale["price_cents"] or 0)
        elif sale["status"] in ("Pendente", "Confirmado"):
            forecast_cents += int(sale["price_cents"] or 0)
    average_ticket_cents = round(realized_cents / completed_count) if completed_count else 0
    return {
        "sales": sales,
        "summary": {
            "records": len(sales),
            "completed_count": completed_count,
            "realized_cents": realized_cents,
            "realized_label": price_label(realized_cents),
            "forecast_cents": forecast_cents,
            "forecast_label": price_label(forecast_cents),
            "average_ticket_cents": average_ticket_cents,
            "average_ticket_label": price_label(average_ticket_cents),
            "site_count": site_count,
            "admin_count": admin_count,
        },
    }


def admin_finance_summary(date_value=None):
    base_date = parse_date(date_value) if date_value else dt.date.today()
    if not base_date:
        base_date = dt.date.today()
    week_start = base_date - dt.timedelta(days=base_date.weekday())
    week_end = week_start + dt.timedelta(days=6)
    month_start = base_date.replace(day=1)
    if month_start.month == 12:
        next_month = dt.date(month_start.year + 1, 1, 1)
    else:
        next_month = dt.date(month_start.year, month_start.month + 1, 1)
    month_end = next_month - dt.timedelta(days=1)
    conn = db()
    day = finance_totals(conn, base_date.isoformat(), base_date.isoformat())
    week = finance_totals(conn, week_start.isoformat(), week_end.isoformat())
    month = finance_totals(conn, month_start.isoformat(), month_end.isoformat())
    conn.close()
    return {
        "date": base_date.isoformat(),
        "week_start": week_start.isoformat(),
        "week_end": week_end.isoformat(),
        "month_start": month_start.isoformat(),
        "month_end": month_end.isoformat(),
        "day": day,
        "week": week,
        "month": month,
    }


def dashboard_summary():
    today_date = dt.date.today()
    today = today_date.isoformat()
    week_end = (today_date + dt.timedelta(days=7)).isoformat()
    conn = db()
    today_total = execute(
        conn,
        "SELECT COUNT(*) AS total FROM appointments WHERE appointment_date = ? AND status != 'Cancelado'",
        (today,),
    ).fetchone()["total"]
    week_total = execute(
        conn,
        """
        SELECT COUNT(*) AS total FROM appointments
        WHERE appointment_date >= ? AND appointment_date <= ? AND status != 'Cancelado'
        """,
        (today, week_end),
    ).fetchone()["total"]
    next_row = execute(
        conn,
        """
        SELECT a.appointment_date, a.appointment_time, c.name AS client_name, s.name AS service_name
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        JOIN services s ON s.id = a.service_id
        WHERE a.status != 'Cancelado'
          AND (a.appointment_date > ? OR (a.appointment_date = ? AND a.appointment_time >= ?))
        ORDER BY a.appointment_date, a.appointment_time
        LIMIT 1
        """,
        (today, today, dt.datetime.now().strftime("%H:%M")),
    ).fetchone()
    forecast = finance_totals(conn, today, week_end)
    today_finance = finance_totals(conn, today, today)
    status_rows = execute(
        conn,
        """
        SELECT status, COUNT(*) AS total
        FROM appointments
        WHERE appointment_date = ?
        GROUP BY status
        """,
        (today,),
    ).fetchall()
    conn.close()
    status_counts = {row["status"]: row["total"] for row in status_rows}
    return {
        "appointments_today": today_total,
        "appointments_week": week_total,
        "pending_today": status_counts.get("Pendente", 0),
        "confirmed_today": status_counts.get("Confirmado", 0),
        "completed_today": status_counts.get("Concluído", 0),
        "canceled_today": status_counts.get("Cancelado", 0),
        "forecast_today_cents": today_finance["forecast_cents"],
        "forecast_today_label": today_finance["forecast_label"],
        "realized_today_cents": today_finance["realized_cents"],
        "realized_today_label": today_finance["realized_label"],
        "forecast_week_cents": forecast["forecast_cents"],
        "forecast_week_label": forecast["forecast_label"],
        "realized_week_cents": forecast["realized_cents"],
        "realized_week_label": forecast["realized_label"],
        "next_appointment": row_dict(next_row),
    }


def appointment_rows(conn, date_value=None, status_filter="", service_filter="", search_filter="", pending_only=False):
    filters = []
    params = []
    if date_value:
        filters.append("a.appointment_date = ?")
        params.append(date_value)
    if pending_only:
        filters.append("a.status = 'Pendente'")
    elif status_filter:
        filters.append("a.status = ?")
        params.append(status_filter)
    if service_filter:
        try:
            service_filter_id = int(service_filter)
        except ValueError:
            raise ValueError("Serviço inválido.")
        filters.append("a.service_id = ?")
        params.append(service_filter_id)
    if search_filter:
        like_value = f"%{search_filter}%"
        filters.append("(c.name LIKE ? OR c.phone LIKE ?)")
        params.extend([like_value, like_value])
    where_sql = f"WHERE {' AND '.join(filters)}" if filters else ""
    rows = execute(
        conn,
        f"""
        SELECT
            a.id, a.service_id, a.client_id, a.appointment_date, a.appointment_time,
            a.notes, a.status, a.source, a.created_at,
            c.name AS client_name, c.phone AS client_phone, c.neighborhood AS client_neighborhood,
            s.name AS service_name, COALESCE(a.charged_price_cents, s.price_cents) AS price_cents,
            s.price_cents AS catalog_price_cents, s.duration_minutes, s.catalog_key AS service_key,
            pc.id AS consent_id, pc.is_minor AS consent_is_minor, pc.status AS consent_status,
            pc.receipt_code AS consent_receipt_code,
            rr.id AS reschedule_request_id,
            rr.requested_date,
            rr.requested_time,
            rr.message AS reschedule_message,
            rr.status AS reschedule_status
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        JOIN services s ON s.id = a.service_id
        LEFT JOIN piercing_consents pc ON pc.appointment_id = a.id
        LEFT JOIN reschedule_requests rr ON rr.id = (
            SELECT id FROM reschedule_requests
            WHERE appointment_id = a.id
            ORDER BY created_at DESC
            LIMIT 1
        )
        {where_sql}
        ORDER BY a.appointment_date, a.appointment_time
        """,
        tuple(params),
    ).fetchall()
    appointments = rows_dict(rows)
    for appointment in appointments:
        services = appointment_service_rows(conn, appointment["id"])
        appointment["services"] = services
        appointment["service_ids"] = [service["id"] for service in services] or [appointment["service_id"]]
        if services:
            appointment["service_names"] = [service["name"] for service in services]
            appointment["duration_minutes"] = sum(int(service["duration_minutes"]) for service in services)
        appointment["price_label"] = price_label(appointment["price_cents"])
        appointment["source_label"] = "Site" if appointment.get("source") == "site" else "Admin"
    return appointments


def month_bounds(month_value):
    try:
        year, month = [int(part) for part in str(month_value).split("-", 1)]
        start = dt.date(year, month, 1)
    except (TypeError, ValueError):
        start = dt.date.today().replace(day=1)
    if start.month == 12:
        next_month = dt.date(start.year + 1, 1, 1)
    else:
        next_month = dt.date(start.year, start.month + 1, 1)
    end = next_month - dt.timedelta(days=1)
    return start, end


def calendar_summary(month_value):
    start, end = month_bounds(month_value)
    conn = db()
    rows = execute(
        conn,
        """
        SELECT
            appointment_date,
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Pendente' THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status = 'Confirmado' THEN 1 ELSE 0 END) AS confirmed,
            SUM(CASE WHEN status = 'Concluído' THEN 1 ELSE 0 END) AS completed,
            SUM(CASE WHEN status = 'Cancelado' THEN 1 ELSE 0 END) AS canceled
        FROM appointments
        WHERE appointment_date >= ? AND appointment_date <= ?
        GROUP BY appointment_date
        ORDER BY appointment_date
        """,
        (start.isoformat(), end.isoformat()),
    ).fetchall()
    conn.close()
    days = []
    for row in rows:
        total = row["total"]
        if total >= 7:
            density = "high"
        elif total >= 4:
            density = "medium"
        else:
            density = "low"
        days.append({**dict(row), "density": density})
    return {
        "month": start.strftime("%Y-%m"),
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": days,
    }


def client_history(client_id):
    conn = db()
    client = execute(
        conn,
        "SELECT id, name, phone, neighborhood, created_at, portal_token_hash FROM clients WHERE id = ?",
        (client_id,),
    ).fetchone()
    if not client:
        conn.close()
        return None
    today = dt.date.today().isoformat()
    now_time = dt.datetime.now().strftime("%H:%M")
    totals = execute(
        conn,
        """
        SELECT
            COUNT(*) AS total_visits,
            COALESCE(SUM(COALESCE(a.charged_price_cents, s.price_cents)), 0) AS total_spent,
            MAX(a.appointment_date) AS last_visit
        FROM appointments a
        JOIN services s ON s.id = a.service_id
        WHERE a.client_id = ? AND a.status = 'Concluído'
        """,
        (client_id,),
    ).fetchone()
    next_row = execute(
        conn,
        """
        SELECT a.appointment_date, a.appointment_time, a.status, s.name AS service_name
        FROM appointments a
        JOIN services s ON s.id = a.service_id
        WHERE a.client_id = ?
          AND a.status != 'Cancelado'
          AND (a.appointment_date > ? OR (a.appointment_date = ? AND a.appointment_time >= ?))
        ORDER BY a.appointment_date, a.appointment_time
        LIMIT 1
        """,
        (client_id, today, today, now_time),
    ).fetchone()
    services = rows_dict(
        execute(
            conn,
            """
            SELECT s.name, COUNT(*) AS total
            FROM appointments a
            JOIN services s ON s.id = a.service_id
            WHERE a.client_id = ? AND a.status = 'Concluído'
            GROUP BY s.name
            ORDER BY total DESC, s.name
            """,
            (client_id,),
        ).fetchall()
    )
    appointments = appointment_rows(conn, None, "", "", "", False)
    appointments = [item for item in appointments if int(item["client_id"]) == int(client_id)]
    conn.close()
    visits = totals["total_visits"]
    client_data = dict(client)
    client_data["portal_protected"] = bool(client_data.pop("portal_token_hash", ""))
    return {
        "client": client_data,
        "total_visits": visits,
        "last_visit": totals["last_visit"],
        "next_appointment": row_dict(next_row),
        "total_spent_cents": totals["total_spent"],
        "total_spent_label": price_label(totals["total_spent"]),
        "services": services,
        "recurring": visits >= 2,
        "appointments": appointments,
    }


def parse_json(handler):
    length = int(handler.headers.get("content-length", 0))
    if length == 0:
        return {}
    return json.loads(handler.rfile.read(length).decode("utf-8"))


def json_default(value):
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    raise TypeError(f"Object of type {value.__class__.__name__} is not JSON serializable")


def parse_multipart_upload(handler):
    content_type = handler.headers.get("Content-Type", "")
    if "multipart/form-data" not in content_type or "boundary=" not in content_type:
        raise ValueError("Envie uma imagem válida.")

    length = int(handler.headers.get("content-length", 0))
    if length <= 0 or length > MAX_GALLERY_UPLOAD_BYTES:
        raise ValueError("A imagem deve ter até 8 MB.")

    boundary = content_type.split("boundary=", 1)[1].strip().strip('"')
    delimiter = f"--{boundary}".encode("utf-8")
    body = handler.rfile.read(length)
    fields = {}
    files = {}

    for part in body.split(delimiter):
        part = part.strip(b"\r\n")
        if not part or part == b"--" or b"\r\n\r\n" not in part:
            continue
        raw_headers, content = part.split(b"\r\n\r\n", 1)
        content = content.rstrip(b"\r\n")
        headers = raw_headers.decode("utf-8", errors="ignore").split("\r\n")
        disposition = next((header for header in headers if header.lower().startswith("content-disposition:")), "")
        content_type_header = next((header for header in headers if header.lower().startswith("content-type:")), "")
        name_match = re.search(r'name="([^"]+)"', disposition)
        if not name_match:
            continue
        name = name_match.group(1)
        filename_match = re.search(r'filename="([^"]*)"', disposition)
        if filename_match:
            files[name] = {
                "filename": filename_match.group(1),
                "content_type": content_type_header.split(":", 1)[1].strip().lower() if ":" in content_type_header else "",
                "content": content,
            }
        else:
            fields[name] = content.decode("utf-8", errors="ignore")
    return fields, files


def image_extension(upload):
    content = upload["content"]
    content_type = upload["content_type"]
    if content_type == "image/jpeg" or content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content_type == "image/png" or content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content_type == "image/webp" or content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        return ".webp"
    return ""


def image_data_url(upload, extension):
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    encoded = base64.b64encode(upload["content"]).decode("ascii")
    return f"data:{mime_types[extension]};base64,{encoded}"


def service_image_path(item_key, extension):
    safe_key = re.sub(r"[^a-z0-9-]", "", item_key.lower())
    return SERVICES_DIR / f"{safe_key}{extension}"


def phone_digits(value):
    return re.sub(r"\D", "", str(value or ""))


def valid_phone(value):
    digits = phone_digits(value)
    return 10 <= len(digits) <= 13


def parse_date(value):
    try:
        return dt.date.fromisoformat(str(value))
    except ValueError:
        return None


def age_on_date(birth_date, reference_date=None):
    born = parse_date(birth_date)
    reference = reference_date or dt.date.today()
    if not born or born > reference or born.year < 1900:
        return None
    return reference.year - born.year - ((reference.month, reference.day) < (born.month, born.day))


def cpf_digits(value):
    return re.sub(r"\D", "", str(value or ""))


def valid_cpf_shape(value):
    digits = cpf_digits(value)
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    numbers = [int(char) for char in digits]
    for index in [9, 10]:
        weight = index + 1
        total = sum(numbers[position] * (weight - position) for position in range(index))
        check = (total * 10 % 11) % 10
        if numbers[index] != check:
            return False
    return True


def json_setting(conn, key, fallback):
    try:
        value = json.loads(setting_value(conn, key, json.dumps(fallback, ensure_ascii=False)))
        return value if isinstance(value, type(fallback)) else fallback
    except (TypeError, ValueError, json.JSONDecodeError):
        return fallback


def piercing_policy_payload(conn):
    try:
        minimum_age = int(setting_value(conn, "piercing_minimum_age", "0"))
    except ValueError:
        minimum_age = 0
    minimum_age = min(17, max(0, minimum_age))
    return {
        "minimum_age": minimum_age,
        "document_check": setting_value(conn, "minor_document_check", "true") == "true",
        "policy_version": setting_value(conn, "minor_policy_version", MINOR_POLICY_VERSION),
        "policy_content": setting_value(conn, "minor_policy_content", MINOR_POLICY_TEXT),
        "term_version": setting_value(conn, "piercing_term_version", CONSENT_TERM_VERSION),
        "term_content": setting_value(conn, "piercing_term_content", CONSENT_TERM_TEXT),
    }


def aftercare_payload(conn, category="geral", service_name=""):
    general = {**AFTERCARE_GENERAL, **json_setting(conn, "aftercare_general", AFTERCARE_GENERAL)}
    specific = json_setting(conn, "aftercare_specific", AFTERCARE_SPECIFIC)
    category = category if category in specific else "geral"
    details = [specific.get(category, specific.get("geral", ""))]
    if category == "industrial" and specific.get("cartilagem"):
        details.insert(0, specific["cartilagem"])
    return {
        "general": general,
        "category": category,
        "specific": details,
        "service_name": service_name,
        "whatsapp_url": f"https://wa.me/{WHATSAPP_NUMBER}",
        "source_url": "https://safepiercing.org/aftercare/",
    }


def mask_cpf(value):
    digits = cpf_digits(value)
    return f"***.***.***-{digits[-2:]}" if len(digits) == 11 else ""


def mask_phone(value):
    digits = phone_digits(value)
    return f"(**) *****-{digits[-4:]}" if len(digits) >= 4 else ""


def utc_timestamp():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def sha256_text(value):
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def evidence_signature(value):
    return hmac.new(SECRET_KEY.encode("utf-8"), str(value).encode("utf-8"), hashlib.sha256).hexdigest()


def new_receipt_code():
    return f"LR-{dt.date.today().year}-{secrets.token_urlsafe(16)}"


def issue_client_portal_token(conn, client_id):
    token = secrets.token_urlsafe(32)
    execute(
        conn,
        "UPDATE clients SET portal_token_hash = ?, portal_token_created_at = ? WHERE id = ?",
        (sha256_text(token), utc_timestamp(), client_id),
    )
    return token


def client_access_allowed(conn, phone, token=""):
    client = execute(
        conn,
        "SELECT id, portal_token_hash FROM clients WHERE phone = ?",
        (phone,),
    ).fetchone()
    if not client:
        return False, False
    expected = str(client["portal_token_hash"] or "")
    if not expected:
        return True, False
    provided = sha256_text(token) if token else ""
    return bool(provided and hmac.compare_digest(provided, expected)), True


def consent_evidence_verified(consent):
    payload = str(consent.get("evidence_payload") or "")
    saved_hash = str(consent.get("evidence_hash") or "")
    saved_signature = str(consent.get("evidence_signature") or "")
    return bool(
        payload
        and saved_hash
        and saved_signature
        and hmac.compare_digest(sha256_text(payload), saved_hash)
        and hmac.compare_digest(evidence_signature(payload), saved_signature)
    )


def is_past_date(value):
    parsed = parse_date(value)
    return parsed is not None and parsed < dt.date.today()


def sign(value):
    digest = hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
    return f"{value}.{digest}"


def verify(signed):
    if not signed or "." not in signed:
        return False
    value, digest = signed.rsplit(".", 1)
    expected = hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, expected)


def price_label(cents):
    formatted = f"{cents / 100:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def to_minutes(value):
    hour, minute = [int(part) for part in value.split(":")]
    return hour * 60 + minute


def to_time(value):
    return f"{value // 60:02d}:{value % 60:02d}"


def weekday_for(date_value):
    return dt.date.fromisoformat(date_value).weekday()


def appointment_service_rows(conn, appointment_id):
    rows = execute(
        conn,
        """
        SELECT s.id, s.catalog_key, s.name, s.price_cents, s.duration_minutes,
               aps.position
        FROM appointment_services aps
        JOIN services s ON s.id = aps.service_id
        WHERE aps.appointment_id = ?
        ORDER BY aps.position, s.id
        """,
        (appointment_id,),
    ).fetchall()
    return rows_dict(rows)


def set_appointment_services(conn, appointment_id, service_ids):
    normalized = []
    for value in service_ids:
        service_id = int(value)
        if service_id not in normalized:
            normalized.append(service_id)
    if not normalized:
        raise ValueError("Selecione ao menos um serviço.")
    placeholders = ",".join("?" for _ in normalized)
    rows = execute(
        conn,
        f"SELECT id FROM services WHERE active = 1 AND id IN ({placeholders})",
        tuple(normalized),
    ).fetchall()
    found = {int(row["id"]) for row in rows}
    if found != set(normalized):
        raise ValueError("Um ou mais serviços são inválidos.")
    execute(conn, "DELETE FROM appointment_services WHERE appointment_id = ?", (appointment_id,))
    for position, service_id in enumerate(normalized):
        execute(
            conn,
            "INSERT INTO appointment_services (appointment_id, service_id, position) VALUES (?, ?, ?)",
            (appointment_id, service_id, position),
        )


def service_selection(conn, service_ids):
    normalized = []
    for value in service_ids:
        try:
            service_id = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("Serviço inválido.") from exc
        if service_id not in normalized:
            normalized.append(service_id)
    if not normalized:
        raise ValueError("Selecione ao menos um serviço.")
    placeholders = ",".join("?" for _ in normalized)
    rows = rows_dict(execute(
        conn,
        f"SELECT id, catalog_key, name, price_cents, duration_minutes FROM services "
        f"WHERE active = 1 AND id IN ({placeholders})",
        tuple(normalized),
    ).fetchall())
    by_id = {int(row["id"]): row for row in rows}
    if set(by_id) != set(normalized):
        raise ValueError("Um ou mais serviços são inválidos.")
    ordered = [by_id[service_id] for service_id in normalized]
    return {
        "services": ordered,
        "duration_minutes": sum(int(row["duration_minutes"]) for row in ordered),
        "price_cents": sum(int(row["price_cents"]) for row in ordered),
    }


def lock_appointment_day(conn, date_value):
    """Serialize writes for one day so the final availability check is atomic."""
    if database.kind == "postgres":
        execute(conn, "SELECT pg_advisory_xact_lock(hashtext(?))", (date_value,))


def appointment_conflicts(conn, date_value, time_value, duration_minutes, exclude_id=None):
    start = to_minutes(time_value)
    end = start + max(1, int(duration_minutes))
    params = [date_value]
    exclude_sql = ""
    if exclude_id is not None:
        exclude_sql = "AND a.id != ?"
        params.append(int(exclude_id))
    rows = execute(
        conn,
        f"""
        SELECT a.id, a.appointment_time,
               COALESCE(SUM(aps_service.duration_minutes), primary_service.duration_minutes) AS duration_minutes
        FROM appointments a
        JOIN services primary_service ON primary_service.id = a.service_id
        LEFT JOIN appointment_services aps ON aps.appointment_id = a.id
        LEFT JOIN services aps_service ON aps_service.id = aps.service_id
        WHERE a.appointment_date = ? AND a.status != 'Cancelado' {exclude_sql}
        GROUP BY a.id, a.appointment_time, primary_service.duration_minutes
        """,
        tuple(params),
    ).fetchall()
    for row in rows:
        existing_start = to_minutes(str(row["appointment_time"])[:5])
        existing_end = existing_start + int(row["duration_minutes"] or 90)
        if start < existing_end and existing_start < end:
            return True
    return False


def slots_for(date_value, service_id=None, duration_minutes=None):
    if not parse_date(date_value):
        return []

    conn = db()
    blocked = execute(
        conn,
        "SELECT 1 FROM blocked_days WHERE block_date = ?", (date_value,)
    ).fetchone()
    if blocked:
        conn.close()
        return []

    working_day = execute(
        conn,
        """
        SELECT 1
        FROM weekly_hours
        WHERE weekday = ? AND active = 1
        LIMIT 1
        """,
        (weekday_for(date_value),),
    ).fetchone()

    # These are the only recurring appointment times. Any other time must be
    # deliberately created for a specific date through the extra-slots panel.
    slots = list(DEFAULT_WEEKLY_SLOTS) if working_day else []

    extra = execute(
        conn,
        "SELECT slot_time FROM extra_slots WHERE slot_date = ?", (date_value,)
    ).fetchall()
    slots.extend([row["slot_time"] for row in extra])

    blocked_slots = execute(
        conn,
        "SELECT slot_time FROM blocked_slots WHERE slot_date = ?", (date_value,)
    ).fetchall()
    blocked_values = {row["slot_time"] for row in blocked_slots}

    try:
        requested = service_selection(conn, [service_id]) if service_id else None
        requested_duration = int(duration_minutes or (requested["duration_minutes"] if requested else 90))
    except ValueError:
        conn.close()
        return []
    available = [
        slot for slot in set(slots)
        if slot not in blocked_values
        and not appointment_conflicts(conn, date_value, slot, requested_duration)
    ]
    conn.close()
    return sorted(available)


def appointment_payload(appointment_id):
    conn = db()
    row = execute(
        conn,
        """
        SELECT
            a.id, a.appointment_date, a.appointment_time, a.notes, a.status,
            c.name AS client_name, c.phone AS client_phone, c.neighborhood AS client_neighborhood,
            s.name AS service_name, COALESCE(a.charged_price_cents, s.price_cents) AS price_cents,
            s.price_cents AS catalog_price_cents, s.duration_minutes, s.catalog_key AS service_key,
            pc.receipt_code
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        JOIN services s ON s.id = a.service_id
        LEFT JOIN piercing_consents pc ON pc.appointment_id = a.id
        WHERE a.id = ?
        """,
        (appointment_id,),
    ).fetchone()
    conn.close()
    data = row_dict(row)
    if not data:
        return None
    is_piercing = str(data.get("service_key") or "").startswith("piercing-")
    if is_piercing:
        message = (
            "Olá, Letícia! Gostaria de verificar a disponibilidade de uma perfuração.\n\n"
            f"Body Piercing: {data['service_name']}\n"
            f"Valor base: {price_label(data['price_cents'])}\n"
            "Joia básica de aço cirúrgico inclusa.\n"
            "Joias com pedras ou modelos especiais podem alterar o valor.\n\n"
            f"Data desejada: {data['appointment_date']}\n"
            f"Horário desejado: {data['appointment_time']}\n"
            f"Nome: {data['client_name']}\n"
            f"Telefone: {data['client_phone']}\n\n"
            f"Comprovante do consentimento: {data.get('receipt_code') or 'registrado no sistema'}\n\n"
            "Este serviço está disponível? Aguardo a confirmação pelo WhatsApp ou pelo sistema."
        )
    else:
        message = (
            "Olá, Letícia! Acabei de solicitar um agendamento.\n\n"
            f"Serviço: {data['service_name']}\n"
            f"Data: {data['appointment_date']}\n"
            f"Horário: {data['appointment_time']}\n"
            f"Nome: {data['client_name']}\n"
            f"Telefone: {data['client_phone']}\n\n"
            "Aguardo confirmação. 💅✨"
        )
    data["whatsapp_url"] = f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(message)}"
    data["price_label"] = price_label(data["price_cents"])
    return data


PANEL_STATUS_TO_SITE = {
    "Agendado": "Pendente",
    "Pendente": "Pendente",
    "Confirmado": "Confirmado",
    "Cancelado": "Cancelado",
    "Concluído": "Concluído",
    "Concluido": "Concluído",
}
SITE_STATUS_TO_PANEL = {
    "Pendente": "Agendado",
    "Confirmado": "Confirmado",
    "Cancelado": "Cancelado",
    "Concluído": "Concluído",
}


def normalized_appointment_status(value, default="Pendente"):
    status = PANEL_STATUS_TO_SITE.get(str(value or default).strip())
    if not status:
        raise ValueError("Status inválido.")
    return status


def integration_appointment_rows(conn, start_date, end_date):
    rows = rows_dict(execute(
        conn,
        """
        SELECT a.id, a.service_id, a.client_id, a.appointment_date, a.appointment_time,
               a.notes, a.status, a.source, a.charged_price_cents, a.created_at, a.updated_at,
               c.name AS client_name, c.phone AS client_phone,
               c.neighborhood AS client_neighborhood
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        WHERE a.appointment_date >= ? AND a.appointment_date <= ?
        ORDER BY a.appointment_date, a.appointment_time, a.id
        """,
        (start_date, end_date),
    ).fetchall())
    for item in rows:
        services = appointment_service_rows(conn, item["id"])
        if not services:
            fallback = execute(
                conn,
                "SELECT id, catalog_key, name, price_cents, duration_minutes, 0 AS position "
                "FROM services WHERE id = ?",
                (item["service_id"],),
            ).fetchone()
            services = [dict(fallback)] if fallback else []
        item["services"] = services
        item["service_ids"] = [service["id"] for service in services]
        item["service_names"] = [service["name"] for service in services]
        item["duration_minutes"] = sum(int(service["duration_minutes"]) for service in services)
        catalog_total = sum(int(service["price_cents"]) for service in services)
        item["price_cents"] = int(
            catalog_total if item["charged_price_cents"] is None else item["charged_price_cents"]
        )
        item["panel_status"] = SITE_STATUS_TO_PANEL.get(item["status"], item["status"])
        item["external_id"] = f"studio-lr:{item['id']}"
    return rows


def integration_snapshot(start_date, end_date):
    conn = db()
    try:
        services = rows_dict(execute(
            conn,
            """
            SELECT id, catalog_key, name, price_cents, duration_minutes, description, active
            FROM services ORDER BY name
            """,
        ).fetchall())
        clients = rows_dict(execute(
            conn,
            """
            SELECT id, name, phone, neighborhood, birth_date, created_at
            FROM clients ORDER BY name
            """,
        ).fetchall())
        hours = rows_dict(execute(
            conn,
            "SELECT id, weekday, start_time, end_time, slot_minutes, active "
            "FROM weekly_hours ORDER BY weekday, start_time",
        ).fetchall())
        blocked_days = rows_dict(execute(
            conn,
            "SELECT id, block_date, reason FROM blocked_days "
            "WHERE block_date >= ? AND block_date <= ? ORDER BY block_date",
            (start_date, end_date),
        ).fetchall())
        blocked_slots = rows_dict(execute(
            conn,
            "SELECT id, slot_date, slot_time, reason FROM blocked_slots "
            "WHERE slot_date >= ? AND slot_date <= ? ORDER BY slot_date, slot_time",
            (start_date, end_date),
        ).fetchall())
        extra_slots = rows_dict(execute(
            conn,
            "SELECT id, slot_date, slot_time, note FROM extra_slots "
            "WHERE slot_date >= ? AND slot_date <= ? ORDER BY slot_date, slot_time",
            (start_date, end_date),
        ).fetchall())
        return {
            "schema_version": 1,
            "generated_at": utc_timestamp(),
            "range": {"from": start_date, "to": end_date},
            "services": services,
            "clients": clients,
            "appointments": integration_appointment_rows(conn, start_date, end_date),
            "availability": {
                "weekly_hours": hours,
                "blocked_days": blocked_days,
                "blocked_slots": blocked_slots,
                "extra_slots": extra_slots,
            },
        }
    finally:
        conn.close()


def client_appointments(phone, access_token=""):
    conn = db()
    allowed, protected = client_access_allowed(conn, phone, access_token)
    if not allowed:
        conn.close()
        return None, protected
    rows = execute(
        conn,
        """
        SELECT
            a.id, a.appointment_date, a.appointment_time, a.notes, a.status,
            c.name AS client_name, c.phone AS client_phone, c.neighborhood AS client_neighborhood,
            s.name AS service_name, s.catalog_key AS service_key, s.aftercare_category,
            pc.id AS consent_id, pc.status AS consent_status, pc.term_version, pc.receipt_code,
            rr.id AS reschedule_request_id,
            rr.requested_date,
            rr.requested_time,
            rr.message AS reschedule_message,
            rr.status AS reschedule_status
        FROM appointments a
        JOIN clients c ON c.id = a.client_id
        JOIN services s ON s.id = a.service_id
        LEFT JOIN piercing_consents pc ON pc.appointment_id = a.id
        LEFT JOIN reschedule_requests rr ON rr.id = (
            SELECT id FROM reschedule_requests
            WHERE appointment_id = a.id
            ORDER BY created_at DESC
            LIMIT 1
        )
        WHERE c.phone = ?
        ORDER BY a.appointment_date DESC, a.appointment_time DESC
        """,
        (phone,),
    ).fetchall()
    conn.close()
    return rows_dict(rows), protected


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        safe_args = list(args)
        if safe_args and isinstance(safe_args[0], str):
            safe_args[0] = re.sub(r"\?[^ ]+ HTTP/", "?[parâmetros ocultos] HTTP/", safe_args[0])
        super().log_message(format, *safe_args)

    def translate_path(self, path):
        parsed = urlparse(path)
        clean_path = parsed.path
        if clean_path == "/admin":
            clean_path = "/admin.html"
        if clean_path in ["/cuidados", "/cuidados/"]:
            clean_path = "/cuidados.html"
        if clean_path in ["/comprovante", "/comprovante/"]:
            clean_path = "/comprovante.html"
        if clean_path == "/":
            clean_path = "/index.html"
        resolved = (PUBLIC / clean_path.lstrip("/")).resolve()
        if PUBLIC.resolve() not in [resolved, *resolved.parents]:
            return str(PUBLIC / "404")
        return str(resolved)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.route_get(parsed)
        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.route_post(parsed)
        self.send_error(404)

    def do_PATCH(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.route_patch(parsed)
        self.send_error(404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            return self.route_delete(parsed)
        self.send_error(404)

    def json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False, default=json_default).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def bad(self, message, status=400):
        self.json({"error": message}, status)

    def end_headers(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/assets/"):
            self.send_header("Cache-Control", "public, max-age=31536000, immutable")
        elif parsed.path.startswith(("/api/public/client-", "/api/public/consent-receipt", "/api/integration/")):
            self.send_header("Cache-Control", "no-store")
        elif parsed.path.endswith((".html", "/")) or parsed.path in ["/admin", "/cuidados", "/comprovante"]:
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def authed(self):
        jar = cookies.SimpleCookie(self.headers.get("Cookie", ""))
        morsel = jar.get("studio_lr_session")
        return verify(morsel.value if morsel else "")

    def require_auth(self):
        if self.authed():
            return True
        self.bad("Login necessário.", 401)
        return False

    def integration_authed(self):
        if not INTEGRATION_TOKEN:
            return False
        authorization = str(self.headers.get("Authorization", ""))
        if not authorization.startswith("Bearer "):
            return False
        provided = authorization[7:].strip()
        return bool(provided and hmac.compare_digest(provided, INTEGRATION_TOKEN))

    def require_integration_auth(self):
        if not INTEGRATION_TOKEN:
            self.bad("Integração administrativa ainda não configurada.", 503)
            return False
        if self.integration_authed():
            return True
        self.bad("Credencial de integração inválida.", 401)
        return False

    def route_get(self, parsed):
        if parsed.path.startswith("/api/integration/v1/"):
            return self.route_integration_get(parsed)
        if parsed.path.startswith("/api/public/") or parsed.path in [
            "/api/health",
            "/api/config",
            "/api/services",
            "/api/availability",
            "/api/gallery",
            "/api/reviews",
            "/api/catalog",
            "/api/client-appointments",
        ]:
            return self.route_public_get(parsed)
        if parsed.path.startswith("/api/admin/"):
            return self.route_admin_get(parsed)
        self.send_error(404)

    def integration_date_range(self, query):
        today = dt.date.today()
        start_value = str(query.get("from", [(today - dt.timedelta(days=30)).isoformat()])[0])
        end_value = str(query.get("to", [(today + dt.timedelta(days=120)).isoformat()])[0])
        start = parse_date(start_value)
        end = parse_date(end_value)
        if not start or not end:
            raise ValueError("Informe datas válidas no formato AAAA-MM-DD.")
        if start > end:
            raise ValueError("A data inicial deve ser anterior à data final.")
        # The authenticated administrative panel needs one complete snapshot so
        # it can preserve historical appointments while reconciling identifiers.
        # This route is protected by INTEGRATION_TOKEN and the database query is
        # bounded, so allow the panel's 2000-2100 synchronization window.
        if (end - start).days > 37000:
            raise ValueError("O intervalo máximo da integração é de cem anos.")
        return start.isoformat(), end.isoformat()

    def route_integration_get(self, parsed):
        if not self.require_integration_auth():
            return
        query = parse_qs(parsed.query)
        if parsed.path == "/api/integration/v1/health":
            return self.json({
                "ok": True,
                "schema_version": 1,
                "database": database.kind,
                "persistent_storage": database.kind == "postgres",
            })
        if parsed.path == "/api/integration/v1/snapshot":
            try:
                start_date, end_date = self.integration_date_range(query)
            except ValueError as exc:
                return self.bad(str(exc))
            return self.json(integration_snapshot(start_date, end_date))
        if parsed.path == "/api/integration/v1/availability":
            date_value = str(query.get("date", [""])[0]).strip()
            service_values = query.get("service_id", []) + query.get("service_ids", [])
            service_ids = []
            for value in service_values:
                service_ids.extend(part for part in str(value).split(",") if part)
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            conn = db()
            try:
                selection = service_selection(conn, service_ids) if service_ids else {"duration_minutes": 90}
                slots = slots_for(date_value, duration_minutes=selection["duration_minutes"])
                return self.json({"date": date_value, "slots": slots})
            except ValueError as exc:
                return self.bad(str(exc))
            finally:
                conn.close()
        self.send_error(404)

    def route_public_get(self, parsed):
        query = parse_qs(parsed.query)
        if parsed.path == "/api/health":
            # --- CORREÇÃO 3: expõe explicitamente se a persistência é
            # durável (Postgres/Supabase) ou volátil (SQLite local), para
            # facilitar o diagnóstico sem precisar olhar os logs. ---
            return self.json(
                {
                    "ok": True,
                    "app_env": APP_ENV,
                    "database": database.kind,
                    "persistent_storage": database.kind == "postgres",
                }
            )
        if parsed.path in ["/api/config", "/api/public/config"]:
            return self.json(
                    {
                        "whatsapp_number": WHATSAPP_NUMBER,
                        "instagram_url": INSTAGRAM_URL,
                    }
                )
        if parsed.path == "/api/public/piercing-consent-config":
            conn = db()
            try:
                policy = piercing_policy_payload(conn)
                return self.json({
                    "minimum_age": policy["minimum_age"],
                    "document_check": policy["document_check"],
                    "policy_version": policy["policy_version"],
                    "policy_content": policy["policy_content"],
                    "term_version": policy["term_version"],
                    "term_content": policy["term_content"],
                })
            finally:
                conn.close()
        if parsed.path == "/api/public/aftercare":
            service_key = str(query.get("service_key", [""])[0]).strip()
            conn = db()
            try:
                service = None
                if service_key:
                    service = execute(
                        conn,
                        "SELECT name, aftercare_category FROM services WHERE catalog_key = ? AND catalog_key LIKE ?",
                        (service_key, "piercing-%"),
                    ).fetchone()
                return self.json({"aftercare": aftercare_payload(
                    conn,
                    service["aftercare_category"] if service else "geral",
                    service["name"] if service else "",
                )})
            finally:
                conn.close()
        if parsed.path in ["/api/services", "/api/public/services"]:
            return self.json({"services": public_services()})
        if parsed.path in ["/api/catalog", "/api/public/catalog"]:
            return self.json({"catalog": public_catalog()})
        if parsed.path in ["/api/client-appointments", "/api/public/client-appointments"]:
            phone = phone_digits(query.get("phone", [""])[0])
            access_token = str(query.get("access", [""])[0]).strip()
            if not valid_phone(phone):
                return self.bad("Informe um WhatsApp válido com DDD.")
            appointments, protected = client_appointments(phone, access_token)
            if appointments is None:
                return self.bad(
                    "Este cadastro está protegido. Abra seu link pessoal recebido no WhatsApp ou peça um novo acesso ao Studio.",
                    403,
                )
            return self.json({"appointments": appointments, "access_protected": protected})
        if parsed.path == "/api/public/consent-receipt":
            code = str(query.get("code", [""])[0]).strip()
            if not re.fullmatch(r"LR-\d{4}-[A-Za-z0-9_-]{12,}", code):
                return self.bad("Comprovante inválido.")
            conn = db()
            try:
                row = execute(conn, """
                    SELECT pc.*, a.appointment_date, a.appointment_time
                    FROM piercing_consents pc
                    JOIN appointments a ON a.id = pc.appointment_id
                    WHERE pc.receipt_code = ?
                """, (code,)).fetchone()
                if not row:
                    return self.bad("Comprovante não encontrado.", 404)
                receipt = dict(row)
                receipt["guardian_cpf"] = mask_cpf(receipt.get("guardian_cpf"))
                receipt["guardian_phone"] = mask_phone(receipt.get("guardian_phone"))
                receipt["integrity_verified"] = consent_evidence_verified(receipt)
                for key in ["ip_address", "user_agent", "evidence_payload", "evidence_signature"]:
                    receipt.pop(key, None)
                return self.json({"receipt": receipt})
            finally:
                conn.close()
        if parsed.path in ["/api/availability", "/api/public/availability"]:
            date_value = query.get("date", [""])[0]
            service_id = query.get("service_id", [""])[0] or None
            if not date_value:
                return self.bad("Informe a data.")
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            if is_past_date(date_value):
                return self.json({"slots": []})
            return self.json({"slots": slots_for(date_value, service_id)})
        if parsed.path in ["/api/gallery", "/api/public/gallery"]:
            return self.json({"gallery": public_gallery()})
        if parsed.path in ["/api/reviews", "/api/public/reviews"]:
            return self.json(
                {
                    "summary": {
                        "rating": 5.0,
                        "label": "5.0 no Google",
                        "note": "Mais de 15 avaliações 5 estrelas de clientes reais.",
                    },
                    "reviews": PUBLIC_REVIEWS,
                }
            )
        self.send_error(404)

    def route_admin_get(self, parsed):
        query = parse_qs(parsed.query)
        if parsed.path == "/api/admin/session":
            return self.json({"authenticated": self.authed()})
        if not self.require_auth():
            return
        conn = db()
        try:
            if parsed.path == "/api/admin/dashboard":
                return self.json({"dashboard": dashboard_summary()})
            if parsed.path == "/api/admin/calendar":
                month_value = query.get("month", [dt.date.today().strftime("%Y-%m")])[0]
                return self.json({"calendar": calendar_summary(month_value)})
            if parsed.path == "/api/admin/pending-appointments":
                return self.json({"appointments": appointment_rows(conn, None, "", "", "", True)})
            if parsed.path == "/api/admin/finance-summary":
                date_value = query.get("date", [dt.date.today().isoformat()])[0]
                return self.json({"finance": admin_finance_summary(date_value)})
            if parsed.path == "/api/admin/services":
                return self.json({"services": admin_services()})
            if parsed.path == "/api/admin/catalog":
                return self.json({"catalog": admin_catalog()})
            if parsed.path == "/api/admin/clients":
                return self.json({"clients": clients_summary()})
            if parsed.path == "/api/admin/finance":
                finance = admin_finance_summary()
                return self.json(
                    {
                        "finance": {
                            "daily_forecast_cents": finance["day"]["forecast_cents"],
                            "daily_forecast_label": finance["day"]["forecast_label"],
                            "daily_realized_cents": finance["day"]["realized_cents"],
                            "daily_realized_label": finance["day"]["realized_label"],
                            "weekly_forecast_cents": finance["week"]["forecast_cents"],
                            "weekly_forecast_label": finance["week"]["forecast_label"],
                            "weekly_realized_cents": finance["week"]["realized_cents"],
                            "weekly_realized_label": finance["week"]["realized_label"],
                            "monthly_forecast_cents": finance["month"]["forecast_cents"],
                            "monthly_forecast_label": finance["month"]["forecast_label"],
                            "monthly_realized_cents": finance["month"]["realized_cents"],
                            "monthly_realized_label": finance["month"]["realized_label"],
                            "expenses_cents": 0,
                            "estimated_profit_cents": 0,
                            "status": "prepared",
                        }
                    }
                )
            if parsed.path == "/api/admin/sales":
                today = dt.date.today()
                default_start = today.replace(day=1).isoformat()
                start_date = query.get("date_from", [default_start])[0]
                end_date = query.get("date_to", [today.isoformat()])[0]
                if not parse_date(start_date) or not parse_date(end_date):
                    return self.bad("Período inválido.")
                if start_date > end_date:
                    return self.bad("A data inicial deve ser anterior à data final.")
                try:
                    payload = sales_summary(
                        conn,
                        start_date,
                        end_date,
                        query.get("status", [""])[0],
                        query.get("source", [""])[0],
                        query.get("service_id", [""])[0],
                        query.get("search", [""])[0].strip(),
                    )
                except ValueError as exc:
                    return self.bad(str(exc))
                return self.json(payload)
            if parsed.path == "/api/admin/gallery":
                return self.json({"gallery": [{**item, "featured": item["index"] == 1} for item in public_gallery()]})
            if parsed.path == "/api/admin/appointments":
                date_value = query.get("date", [dt.date.today().isoformat()])[0]
                status_filter = query.get("status", [""])[0]
                service_filter = query.get("service_id", [""])[0]
                search_filter = query.get("search", [""])[0].strip()
                try:
                    appointments = appointment_rows(conn, date_value, status_filter, service_filter, search_filter)
                except ValueError as exc:
                    return self.bad(str(exc))
                return self.json({"appointments": appointments})
            if parsed.path == "/api/admin/piercing-consents":
                rows = rows_dict(execute(conn, """
                    SELECT pc.id, pc.appointment_id, pc.client_name, pc.is_minor,
                           pc.guardian_name, pc.guardian_cpf, pc.guardian_phone,
                           pc.service_name, pc.term_version, pc.accepted_at, pc.status,
                           pc.receipt_code,
                           a.appointment_date, a.appointment_time
                    FROM piercing_consents pc
                    JOIN appointments a ON a.id = pc.appointment_id
                    ORDER BY pc.accepted_at DESC
                """).fetchall())
                for item in rows:
                    item["guardian_cpf"] = mask_cpf(item.get("guardian_cpf"))
                    item["guardian_phone"] = mask_phone(item.get("guardian_phone"))
                return self.json({"consents": rows})
            if parsed.path == "/api/admin/piercing-config":
                services = rows_dict(execute(conn, """
                    SELECT id, catalog_key, name, minor_policy, aftercare_category
                    FROM services WHERE catalog_key LIKE ? ORDER BY name
                """, ("piercing-%",)).fetchall())
                return self.json({
                    "policy": piercing_policy_payload(conn),
                    "aftercare": {
                        "general": {**AFTERCARE_GENERAL, **json_setting(conn, "aftercare_general", AFTERCARE_GENERAL)},
                        "specific": json_setting(conn, "aftercare_specific", AFTERCARE_SPECIFIC),
                    },
                    "services": services,
                })
            if parsed.path == "/api/admin/settings":
                hours = rows_dict(
                    execute(
                        conn,
                        "SELECT * FROM weekly_hours ORDER BY weekday, start_time",
                    ).fetchall()
                )
                blocked = rows_dict(
                    execute(conn, "SELECT * FROM blocked_days ORDER BY block_date").fetchall()
                )
                extras = rows_dict(
                    execute(conn, "SELECT * FROM extra_slots ORDER BY slot_date, slot_time").fetchall()
                )
                blocked_slots = rows_dict(
                    execute(conn, "SELECT * FROM blocked_slots ORDER BY slot_date, slot_time").fetchall()
                )
                return self.json({"hours": hours, "blocked_days": blocked, "blocked_slots": blocked_slots, "extra_slots": extras})
            if parsed.path == "/api/admin/config":
                return self.json(
                    {
                        "config": {
                            "app_env": APP_ENV,
                            "database": database.kind,
                            "whatsapp_configured": bool(WHATSAPP_NUMBER),
                            "admin_password_configured": bool(ADMIN_PASSWORD),
                        }
                    }
                )
            parts = parsed.path.strip("/").split("/")
            if len(parts) == 4 and parts[:3] == ["api", "admin", "piercing-consents"]:
                try:
                    consent_id = int(parts[3])
                except ValueError:
                    return self.bad("Termo inválido.")
                consent = execute(conn, """
                    SELECT pc.*, a.appointment_date, a.appointment_time
                    FROM piercing_consents pc
                    JOIN appointments a ON a.id = pc.appointment_id
                    WHERE pc.id = ?
                """, (consent_id,)).fetchone()
                if not consent:
                    return self.bad("Termo não encontrado.", 404)
                consent_data = dict(consent)
                consent_data["integrity_verified"] = consent_evidence_verified(consent_data)
                return self.json({"consent": consent_data})
            if len(parts) == 4 and parts[:3] == ["api", "admin", "clients"]:
                try:
                    history = client_history(int(parts[3]))
                except ValueError:
                    return self.bad("Cliente inválida.")
                if not history:
                    return self.bad("Cliente não encontrada.", 404)
                return self.json({"history": history})
            self.send_error(404)
        finally:
            conn.close()

    def route_post(self, parsed):
        if parsed.path.startswith("/api/integration/v1/"):
            return self.route_integration_post(parsed)
        if parsed.path in [
            "/api/appointments", "/api/public/appointments",
            "/api/public/client-consent", "/api/public/client-aftercare",
        ]:
            return self.route_public_post(parsed)
        if parsed.path in ["/api/reschedule-requests", "/api/public/reschedule-requests"]:
            return self.route_public_post(parsed)
        if parsed.path.startswith("/api/admin/"):
            return self.route_admin_post(parsed)
        self.send_error(404)

    def integration_service_ids(self, payload, current_service_id=None):
        values = payload.get("service_ids")
        if values is None and isinstance(payload.get("services"), list):
            values = [item.get("id") if isinstance(item, dict) else item for item in payload["services"]]
        if values is None and payload.get("service_id") is not None:
            values = [payload.get("service_id")]
        if values is None and current_service_id is not None:
            values = [current_service_id]
        if not isinstance(values, list):
            values = [values]
        return values

    def integration_appointment_response(self, conn, appointment_id):
        row = execute(
            conn,
            "SELECT appointment_date FROM appointments WHERE id = ?",
            (appointment_id,),
        ).fetchone()
        if not row:
            return None
        matches = integration_appointment_rows(
            conn,
            str(row["appointment_date"]),
            str(row["appointment_date"]),
        )
        return next((item for item in matches if int(item["id"]) == int(appointment_id)), None)

    def route_integration_post(self, parsed):
        if not self.require_integration_auth():
            return
        try:
            payload = parse_json(self)
        except json.JSONDecodeError:
            return self.bad("JSON inválido.")

        if parsed.path == "/api/integration/v1/appointments":
            client = payload.get("client", {}) if isinstance(payload.get("client"), dict) else {}
            client_name = str(client.get("name", payload.get("client_name", ""))).strip()
            client_phone = phone_digits(client.get("phone", payload.get("client_phone", "")))
            neighborhood = str(client.get("neighborhood", payload.get("client_neighborhood", ""))).strip()
            date_value = str(payload.get("date", payload.get("appointment_date", ""))).strip()
            time_value = str(payload.get("time", payload.get("appointment_time", ""))).strip()[:5]
            notes = str(payload.get("notes", "")).strip()
            idempotency_key = str(
                self.headers.get("Idempotency-Key", payload.get("idempotency_key", ""))
            ).strip()[:200]
            if not client_name:
                return self.bad("Informe o nome da cliente.")
            if not valid_phone(client_phone):
                return self.bad("Informe um WhatsApp válido com DDD.")
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            try:
                dt.datetime.strptime(time_value, "%H:%M")
                status = normalized_appointment_status(payload.get("status", "Pendente"))
            except ValueError as exc:
                return self.bad(str(exc) if str(exc) else "Informe um horário válido.")

            conn = db()
            try:
                if idempotency_key:
                    existing = execute(
                        conn,
                        "SELECT appointment_id FROM integration_keys WHERE idempotency_key = ?",
                        (idempotency_key,),
                    ).fetchone()
                    if existing and existing["appointment_id"]:
                        return self.json({
                            "appointment": self.integration_appointment_response(conn, existing["appointment_id"]),
                            "idempotent_replay": True,
                        })
                selection = service_selection(conn, self.integration_service_ids(payload))
                lock_appointment_day(conn, date_value)
                if status != "Cancelado" and appointment_conflicts(
                    conn, date_value, time_value, selection["duration_minutes"]
                ):
                    return self.bad("Esse período não está mais disponível.", 409)
                execute(
                    conn,
                    """
                    INSERT INTO clients (name, phone, neighborhood)
                    VALUES (?, ?, ?)
                    ON CONFLICT(phone) DO UPDATE SET
                        name = excluded.name,
                        neighborhood = CASE WHEN excluded.neighborhood != ''
                            THEN excluded.neighborhood ELSE clients.neighborhood END
                    """,
                    (client_name, client_phone, neighborhood),
                )
                client_id = execute(
                    conn, "SELECT id FROM clients WHERE phone = ?", (client_phone,)
                ).fetchone()["id"]
                price_value = payload.get("price_cents", selection["price_cents"])
                try:
                    charged_price_cents = int(price_value)
                except (TypeError, ValueError):
                    return self.bad("Informe um valor válido em centavos.")
                if charged_price_cents < 0:
                    return self.bad("Informe um valor válido em centavos.")
                primary_service_id = selection["services"][0]["id"]
                params = (
                    primary_service_id, client_id, date_value, time_value, notes,
                    charged_price_cents, "admin", status,
                )
                if database.kind == "postgres":
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes,
                             charged_price_cents, source, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        RETURNING id
                        """,
                        params,
                    )
                    appointment_id = cursor.fetchone()["id"]
                else:
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes,
                             charged_price_cents, source, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        params,
                    )
                    appointment_id = cursor.lastrowid
                set_appointment_services(
                    conn, appointment_id, [service["id"] for service in selection["services"]]
                )
                if idempotency_key:
                    execute(
                        conn,
                        "INSERT INTO integration_keys (idempotency_key, operation, appointment_id) "
                        "VALUES (?, 'create_appointment', ?)",
                        (idempotency_key, appointment_id),
                    )
                conn.commit()
                return self.json({
                    "appointment": self.integration_appointment_response(conn, appointment_id),
                    "idempotent_replay": False,
                }, 201)
            except ValueError as exc:
                conn.rollback()
                return self.bad(str(exc))
            except Exception as exc:
                conn.rollback()
                if exc.__class__.__name__ in ["IntegrityError", "UniqueViolation"]:
                    return self.bad("Conflito ao salvar: horário ocupado ou operação repetida.", 409)
                raise
            finally:
                conn.close()

        if parsed.path == "/api/integration/v1/blocked-slots":
            date_value = str(payload.get("date", payload.get("slot_date", ""))).strip()
            time_value = str(payload.get("time", payload.get("slot_time", ""))).strip()[:5]
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            try:
                dt.datetime.strptime(time_value, "%H:%M")
            except ValueError:
                return self.bad("Informe um horário válido.")
            conn = db()
            try:
                cursor = execute(
                    conn,
                    """
                    INSERT INTO blocked_slots (slot_date, slot_time, reason)
                    VALUES (?, ?, ?)
                    ON CONFLICT(slot_date, slot_time) DO UPDATE SET reason = excluded.reason
                    RETURNING id
                    """,
                    (date_value, time_value, str(payload.get("reason", "")).strip()),
                )
                row = cursor.fetchone()
                conn.commit()
                return self.json({"ok": True, "id": row["id"] if row else None}, 201)
            finally:
                conn.close()

        self.send_error(404)

    def route_public_post(self, parsed):
        try:
            payload = parse_json(self)
        except json.JSONDecodeError:
            return self.bad("JSON inválido.")

        if parsed.path in ["/api/public/client-consent", "/api/public/client-aftercare"]:
            try:
                appointment_id = int(payload.get("appointment_id", 0))
            except (TypeError, ValueError):
                return self.bad("Agendamento inválido.")
            phone = phone_digits(payload.get("phone", ""))
            if not valid_phone(phone):
                return self.bad("Informe um WhatsApp válido com DDD.")
            conn = db()
            try:
                allowed, _ = client_access_allowed(conn, phone, str(payload.get("access_token", "")).strip())
                if not allowed:
                    return self.bad("Acesso inválido. Abra seu link pessoal recebido no WhatsApp.", 403)
                row = execute(
                    conn,
                    """
                    SELECT a.id, a.status AS appointment_status, s.name AS service_name,
                           s.catalog_key AS service_key, s.aftercare_category,
                           pc.id AS consent_id, pc.client_name, pc.client_birth_date,
                           pc.client_age, pc.is_minor, pc.term_version, pc.term_content,
                           pc.term_hash, pc.minor_policy_version, pc.minor_policy_content,
                           pc.guardian_name, pc.guardian_cpf, pc.guardian_phone,
                           pc.guardian_relationship, pc.accepted_at, pc.status,
                           pc.receipt_code, pc.term_accepted, pc.truth_confirmed,
                           pc.anatomy_confirmed, pc.guardian_authorization
                    FROM appointments a
                    JOIN clients c ON c.id = a.client_id
                    JOIN services s ON s.id = a.service_id
                    LEFT JOIN piercing_consents pc ON pc.appointment_id = a.id
                    WHERE a.id = ? AND c.phone = ? AND s.catalog_key LIKE ?
                    """,
                    (appointment_id, phone, "piercing-%"),
                ).fetchone()
                if not row:
                    return self.bad("Agendamento não encontrado para esse WhatsApp.", 404)
                data = dict(row)
                if parsed.path.endswith("client-aftercare"):
                    care = aftercare_payload(conn, data["aftercare_category"], data["service_name"])
                    care["appointment_status"] = data["appointment_status"]
                    return self.json({"aftercare": care})
                if not data.get("consent_id"):
                    return self.bad("Termo de consentimento não encontrado.", 404)
                data["guardian_cpf"] = mask_cpf(data.get("guardian_cpf"))
                data["guardian_phone"] = mask_phone(data.get("guardian_phone"))
                data.pop("aftercare_category", None)
                data.pop("appointment_status", None)
                return self.json({"consent": data})
            finally:
                conn.close()

        if parsed.path in ["/api/appointments", "/api/public/appointments"]:
            required = ["service_id", "date", "time", "name", "phone"]
            if any(not str(payload.get(field, "")).strip() for field in required):
                return self.bad("Preencha serviço, data, horário, nome e telefone.")

            try:
                service_id = int(payload["service_id"])
            except (TypeError, ValueError):
                return self.bad("Serviço inválido.")

            client_name = str(payload["name"]).strip()
            phone = phone_digits(payload["phone"])
            neighborhood = str(payload.get("neighborhood", "")).strip()
            date_value = str(payload["date"]).strip()
            time_value = str(payload["time"]).strip()
            notes = str(payload.get("notes", "")).strip()

            if not client_name:
                return self.bad("Informe seu nome.")
            if not valid_phone(phone):
                return self.bad("Informe um WhatsApp válido com DDD.")
            if not neighborhood:
                return self.bad("Informe seu bairro.")
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            if is_past_date(date_value):
                return self.bad("Escolha uma data atual ou futura.")

            service_check = None
            consent_data = None
            conn = db()
            try:
                service_check = execute(
                    conn,
                    """
                    SELECT id, name, catalog_key, price_cents, duration_minutes, minor_policy
                    FROM services WHERE id = ? AND active = 1
                    """,
                    (service_id,),
                ).fetchone()
                if service_check and str(service_check["catalog_key"] or "").startswith("piercing-"):
                    policy = piercing_policy_payload(conn)
                    birth_date = str(payload.get("birth_date", "")).strip()
                    client_age = age_on_date(birth_date)
                    if client_age is None:
                        return self.bad("Informe uma data de nascimento válida.")
                    is_minor = client_age < 18
                    if client_age < policy["minimum_age"]:
                        return self.bad(f"Este procedimento está disponível a partir de {policy['minimum_age']} anos.", 403)
                    if client_age < 18 and service_check["minor_policy"] == "adult_only":
                        return self.bad("Este procedimento está disponível somente para maiores de 18 anos.", 403)
                    required_acceptances = ["term_accepted", "truth_confirmed", "anatomy_confirmed"]
                    if any(payload.get(field) is not True for field in required_acceptances):
                        return self.bad("Leia e aceite todos os itens obrigatórios do termo.")
                    guardian_required = is_minor and service_check["minor_policy"] != "minors_allowed"
                    guardian = {
                        "name": str(payload.get("guardian_name", "")).strip(),
                        "cpf": cpf_digits(payload.get("guardian_cpf", "")),
                        "birth_date": str(payload.get("guardian_birth_date", "")).strip(),
                        "phone": phone_digits(payload.get("guardian_phone", "")),
                        "relationship": str(payload.get("guardian_relationship", "")).strip(),
                    }
                    if guardian_required:
                        if payload.get("guardian_authorization") is not True:
                            return self.bad("O responsável legal precisa autorizar o procedimento.")
                        if not all(guardian.values()):
                            return self.bad("Preencha todos os dados do responsável legal.")
                        if not valid_cpf_shape(guardian["cpf"]):
                            return self.bad("Informe um CPF válido para o responsável.")
                        guardian_age = age_on_date(guardian["birth_date"])
                        if guardian_age is None or guardian_age < 18:
                            return self.bad("O responsável legal deve ser maior de 18 anos.")
                        if not valid_phone(guardian["phone"]):
                            return self.bad("Informe um WhatsApp válido para o responsável.")
                    term_hash = hashlib.sha256(policy["term_content"].encode("utf-8")).hexdigest()
                    consent_data = {
                        "birth_date": birth_date,
                        "age": client_age,
                        "is_minor": is_minor,
                        "policy": policy,
                        "guardian": guardian if guardian_required else {key: "" for key in guardian},
                        "term_hash": term_hash,
                    }
            finally:
                conn.close()
            if not service_check:
                return self.bad("Serviço inválido.")

            if time_value not in slots_for(date_value, service_id):
                return self.bad("Esse horário não está mais disponível.", 409)

            conn = db()
            try:
                lock_appointment_day(conn, date_value)
                if appointment_conflicts(
                    conn, date_value, time_value, int(service_check["duration_minutes"] or 90)
                ):
                    return self.bad("Esse horário não está mais disponível.", 409)
                birth_date_value = consent_data["birth_date"] if consent_data else ""
                execute(conn, """
                    INSERT INTO clients (name, phone, birth_date)
                    VALUES (?, ?, ?)
                    ON CONFLICT(phone) DO UPDATE SET name = excluded.name,
                        birth_date = CASE WHEN excluded.birth_date != '' THEN excluded.birth_date ELSE clients.birth_date END
                    """, (client_name, phone, birth_date_value))
                execute(
                    conn,
                    "UPDATE clients SET neighborhood = ? WHERE phone = ?",
                    (neighborhood, phone),
                )
                client_id = execute(
                    conn,
                    "SELECT id FROM clients WHERE phone = ?", (phone,)
                ).fetchone()["id"]
                portal_row = execute(
                    conn, "SELECT portal_token_hash FROM clients WHERE id = ?", (client_id,)
                ).fetchone()
                portal_access_token = ""
                if not portal_row["portal_token_hash"]:
                    portal_access_token = issue_client_portal_token(conn, client_id)
                appointment_params = (
                    service_id,
                    client_id,
                    date_value,
                    time_value,
                    notes,
                    service_check["price_cents"],
                )
                if database.kind == "postgres":
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes, charged_price_cents)
                        VALUES (?, ?, ?, ?, ?, ?)
                        RETURNING id
                        """,
                        appointment_params,
                    )
                    appointment_id = cursor.fetchone()["id"]
                else:
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes, charged_price_cents)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        appointment_params,
                    )
                    appointment_id = cursor.lastrowid
                set_appointment_services(conn, appointment_id, [service_id])
                if consent_data:
                    guardian = consent_data["guardian"]
                    policy = consent_data["policy"]
                    technical_ip = str(self.client_address[0] if self.client_address else "")[:64]
                    user_agent = str(self.headers.get("User-Agent", ""))[:500]
                    accepted_at = utc_timestamp()
                    receipt_code = new_receipt_code()
                    evidence = {
                        "receipt_code": receipt_code,
                        "appointment_id": appointment_id,
                        "client_id": client_id,
                        "client_name": client_name,
                        "client_birth_date": consent_data["birth_date"],
                        "client_age": consent_data["age"],
                        "is_minor": consent_data["is_minor"],
                        "service_id": service_id,
                        "service_name": service_check["name"],
                        "service_key": service_check["catalog_key"],
                        "term_version": policy["term_version"],
                        "term_hash": consent_data["term_hash"],
                        "minor_policy_version": policy["policy_version"] if consent_data["is_minor"] else "",
                        "term_accepted": True,
                        "truth_confirmed": True,
                        "anatomy_confirmed": True,
                        "guardian_authorization": bool(payload.get("guardian_authorization")) if consent_data["is_minor"] else False,
                        "guardian_name": guardian["name"],
                        "guardian_cpf": guardian["cpf"],
                        "guardian_birth_date": guardian["birth_date"],
                        "guardian_phone": guardian["phone"],
                        "guardian_relationship": guardian["relationship"],
                        "accepted_at": accepted_at,
                        "acceptance_method": "web_checkbox",
                        "ip_address": technical_ip,
                        "user_agent": user_agent,
                    }
                    evidence_json = json.dumps(
                        evidence, ensure_ascii=False, sort_keys=True, separators=(",", ":")
                    )
                    evidence_hash_value = sha256_text(evidence_json)
                    execute(
                        conn,
                        """
                        INSERT INTO piercing_consents (
                            appointment_id, client_id, client_name, client_birth_date,
                            client_age, is_minor, service_id, service_name, service_key,
                            term_version, term_content, term_hash,
                            minor_policy_version, minor_policy_content,
                            guardian_name, guardian_cpf, guardian_birth_date,
                            guardian_phone, guardian_relationship, accepted_at, ip_address, user_agent,
                            receipt_code, term_accepted, truth_confirmed, anatomy_confirmed,
                            guardian_authorization, acceptance_method, evidence_payload,
                            evidence_hash, evidence_signature
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            appointment_id, client_id, client_name, consent_data["birth_date"],
                            consent_data["age"], 1 if consent_data["is_minor"] else 0,
                            service_id, service_check["name"], service_check["catalog_key"],
                            policy["term_version"], policy["term_content"], consent_data["term_hash"],
                            policy["policy_version"] if consent_data["is_minor"] else "",
                            policy["policy_content"] if consent_data["is_minor"] else "",
                            guardian["name"], guardian["cpf"], guardian["birth_date"],
                            guardian["phone"], guardian["relationship"], accepted_at, technical_ip, user_agent,
                            receipt_code, True, True, True,
                            evidence["guardian_authorization"], "web_checkbox", evidence_json,
                            evidence_hash_value, evidence_signature(evidence_json),
                        ),
                    )
                conn.commit()
                return self.json({
                    "appointment": appointment_payload(appointment_id),
                    "client_access": {"phone": phone, "token": portal_access_token},
                }, 201)
            except Exception as exc:
                if exc.__class__.__name__ not in ["IntegrityError", "UniqueViolation"]:
                    raise
                return self.bad("Esse horário acabou de ser reservado.", 409)
            finally:
                conn.close()

        if parsed.path in ["/api/reschedule-requests", "/api/public/reschedule-requests"]:
            try:
                appointment_id = int(payload.get("appointment_id", "0"))
            except (TypeError, ValueError):
                return self.bad("Agendamento inválido.")
            phone = phone_digits(payload.get("phone", ""))
            requested_date = str(payload.get("requested_date", "")).strip()
            requested_time = str(payload.get("requested_time", "")).strip()
            message = str(payload.get("message", "")).strip()

            if not valid_phone(phone):
                return self.bad("Informe um WhatsApp válido com DDD.")
            if not requested_date and not requested_time and not message:
                return self.bad("Informe uma sugestão de data, horário ou observação.")
            if requested_date and not parse_date(requested_date):
                return self.bad("Informe uma data válida.")

            conn = db()
            try:
                allowed, _ = client_access_allowed(conn, phone, str(payload.get("access_token", "")).strip())
                if not allowed:
                    return self.bad("Acesso inválido. Abra seu link pessoal recebido no WhatsApp.", 403)
                current = execute(
                    conn,
                    """
                    SELECT a.id, a.client_id
                    FROM appointments a
                    JOIN clients c ON c.id = a.client_id
                    WHERE a.id = ? AND c.phone = ? AND a.status IN ('Pendente', 'Confirmado')
                    """,
                    (appointment_id, phone),
                ).fetchone()
                if not current:
                    return self.bad("Agendamento não encontrado para esse WhatsApp.", 404)
                execute(
                    conn,
                    """
                    INSERT INTO reschedule_requests
                        (appointment_id, client_id, requested_date, requested_time, message)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (appointment_id, current["client_id"], requested_date, requested_time, message),
                )
                conn.commit()
                return self.json({"ok": True}, 201)
            finally:
                conn.close()

        self.send_error(404)

    def route_admin_post(self, parsed):
        parts = parsed.path.strip("/").split("/")
        if len(parts) == 5 and parts[:3] == ["api", "admin", "clients"] and parts[4] == "portal-access":
            if not self.require_auth():
                return
            try:
                client_id = int(parts[3])
            except ValueError:
                return self.bad("Cliente inválida.")
            conn = db()
            try:
                client = execute(conn, "SELECT id, name, phone FROM clients WHERE id = ?", (client_id,)).fetchone()
                if not client:
                    return self.bad("Cliente não encontrada.", 404)
                token = issue_client_portal_token(conn, client_id)
                conn.commit()
                return self.json({"client": dict(client), "access_token": token})
            finally:
                conn.close()
        if len(parts) == 5 and parts[:4] == ["api", "admin", "catalog", "photo"]:
            if not self.require_auth():
                return
            item_key = parts[4]
            default = next((item for item in CATALOG_DEFAULTS if item["key"] == item_key), None)
            if not default:
                return self.bad("Item do catálogo não encontrado.", 404)
            try:
                fields, files = parse_multipart_upload(self)
            except ValueError:
                return self.bad("Não foi possível ler a imagem enviada.")

            upload = files.get("photo")
            if not upload or not upload["content"]:
                return self.bad("Escolha uma imagem para enviar.")
            extension = image_extension(upload)
            if extension not in GALLERY_EXTENSIONS:
                return self.bad("Use uma imagem JPG, PNG ou WebP.")
            if len(upload["content"]) > MAX_GALLERY_UPLOAD_BYTES:
                return self.bad("A imagem deve ter até 8 MB.")

            if database.kind == "postgres" or APP_ENV == "production":
                image_value = image_data_url(upload, extension)
            else:
                SERVICES_DIR.mkdir(parents=True, exist_ok=True)
                for old_extension in GALLERY_EXTENSIONS:
                    old_path = service_image_path(item_key, old_extension)
                    if old_path.exists():
                        old_path.unlink()
                target = service_image_path(item_key, extension)
                target.write_bytes(upload["content"])
                image_value = asset_url(target)

            conn = db()
            try:
                overrides = catalog_overrides(conn)
                current = overrides.get(item_key, {}) if isinstance(overrides.get(item_key), dict) else {}
                current.update({"image": image_value, "icon": ""})
                overrides[item_key] = current
                set_setting_value(conn, "catalog_overrides", json.dumps(overrides, ensure_ascii=False))
                conn.commit()
                updated = next((item for item in public_catalog() if item["key"] == item_key), None)
                return self.json({"ok": True, "item": updated})
            finally:
                conn.close()

        if parsed.path == "/api/admin/gallery":
            if not self.require_auth():
                return
            try:
                fields, files = parse_multipart_upload(self)
                index = int(fields.get("index", "0"))
            except (ValueError, TypeError):
                return self.bad("Não foi possível ler a imagem enviada.")

            if index < 1 or index > 18:
                return self.bad("Foto inválida.")
            upload = files.get("photo")
            if not upload or not upload["content"]:
                return self.bad("Escolha uma imagem para enviar.")
            extension = image_extension(upload)
            if extension not in GALLERY_EXTENSIONS:
                return self.bad("Use uma imagem JPG, PNG ou WebP.")
            if len(upload["content"]) > MAX_GALLERY_UPLOAD_BYTES:
                return self.bad("A imagem deve ter até 8 MB.")

            GALLERY_DIR.mkdir(parents=True, exist_ok=True)
            for old_extension in GALLERY_EXTENSIONS:
                old_path = GALLERY_DIR / f"galeria-{index:02d}{old_extension}"
                if old_path.exists():
                    old_path.unlink()
            target = GALLERY_DIR / f"galeria-{index:02d}{extension}"
            target.write_bytes(upload["content"])
            item = public_gallery()[index - 1]
            return self.json({"ok": True, "photo": item})

        try:
            payload = parse_json(self)
        except json.JSONDecodeError:
            return self.bad("JSON inválido.")
        if parsed.path == "/api/admin/login":
            password = str(payload.get("password", ""))
            if not hmac.compare_digest(password, ADMIN_PASSWORD):
                return self.bad("Senha incorreta.", 401)
            session_value = sign(secrets.token_urlsafe(24))
            body = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", f"studio_lr_session={session_value}; HttpOnly; Path=/; SameSite=Lax")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/admin/logout":
            body = json.dumps({"ok": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Set-Cookie", "studio_lr_session=; HttpOnly; Path=/; Max-Age=0; SameSite=Lax")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/admin/appointments":
            if not self.require_auth():
                return
            try:
                client_id = int(payload.get("client_id", "0"))
                service_id = int(payload.get("service_id", "0"))
            except (TypeError, ValueError):
                return self.bad("Selecione uma cliente e um serviço válidos.")
            date_value = str(payload.get("date", "")).strip()
            time_value = str(payload.get("time", "")).strip()
            notes = str(payload.get("notes", "")).strip()
            status = str(payload.get("status", "Concluído")).strip()
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            try:
                dt.datetime.strptime(time_value, "%H:%M")
            except ValueError:
                return self.bad("Informe um horário válido.")
            if status not in ["Pendente", "Confirmado", "Cancelado", "Concluído"]:
                return self.bad("Status inválido.")

            conn = db()
            try:
                client = execute(conn, "SELECT id FROM clients WHERE id = ?", (client_id,)).fetchone()
                service = execute(
                    conn,
                    "SELECT id, price_cents, duration_minutes FROM services WHERE id = ?",
                    (service_id,),
                ).fetchone()
                if not client:
                    return self.bad("Cliente não encontrada.", 404)
                if not service:
                    return self.bad("Serviço não encontrado.", 404)
                lock_appointment_day(conn, date_value)
                if status != "Cancelado" and appointment_conflicts(
                    conn, date_value, time_value, service["duration_minutes"]
                ):
                    return self.bad("Esse período já está ocupado.", 409)
                charged_price_cents = price_cents_from_label(payload.get("price"))
                if charged_price_cents is None:
                    charged_price_cents = int(service["price_cents"])
                params = (service_id, client_id, date_value, time_value, notes, charged_price_cents, status)
                if database.kind == "postgres":
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes, charged_price_cents, source, status)
                        VALUES (?, ?, ?, ?, ?, ?, 'admin', ?)
                        RETURNING id
                        """,
                        params,
                    )
                    appointment_id = cursor.fetchone()["id"]
                else:
                    cursor = execute(
                        conn,
                        """
                        INSERT INTO appointments
                            (service_id, client_id, appointment_date, appointment_time, notes, charged_price_cents, source, status)
                        VALUES (?, ?, ?, ?, ?, ?, 'admin', ?)
                        """,
                        params,
                    )
                    appointment_id = cursor.lastrowid
                set_appointment_services(conn, appointment_id, [service_id])
                conn.commit()
                admin_log(f"atendimento manual criado: #{appointment_id} {date_value} {time_value}")
                return self.json({"appointment": appointment_payload(appointment_id)}, 201)
            except Exception as exc:
                if exc.__class__.__name__ not in ["IntegrityError", "UniqueViolation"]:
                    raise
                return self.bad("Já existe um atendimento nesse dia e horário.", 409)
            finally:
                conn.close()

        if parsed.path == "/api/admin/blocked-days":
            if not self.require_auth():
                return
            date_value = payload.get("date", "")
            if not date_value:
                return self.bad("Informe a data.")
            conn = db()
            execute(
                conn,
                """
                INSERT INTO blocked_days (block_date, reason)
                VALUES (?, ?)
                ON CONFLICT(block_date) DO NOTHING
                """,
                (date_value, payload.get("reason", "").strip()),
            )
            conn.commit()
            conn.close()
            admin_log(f"bloqueio de dia criado: {date_value}")
            return self.json({"ok": True}, 201)

        if parsed.path == "/api/admin/blocked-slots":
            if not self.require_auth():
                return
            date_value = str(payload.get("date", "")).strip()
            time_value = str(payload.get("time", "")).strip()
            if not date_value or not time_value:
                return self.bad("Informe data e horário.")
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            conn = db()
            execute(
                conn,
                """
                INSERT INTO blocked_slots (slot_date, slot_time, reason)
                VALUES (?, ?, ?)
                ON CONFLICT(slot_date, slot_time) DO NOTHING
                """,
                (date_value, time_value, payload.get("reason", "").strip()),
            )
            conn.commit()
            conn.close()
            admin_log(f"bloqueio de horário criado: {date_value} {time_value}")
            return self.json({"ok": True}, 201)

        if parsed.path == "/api/admin/extra-slots":
            if not self.require_auth():
                return
            date_value = payload.get("date", "")
            time_value = payload.get("time", "")
            if not date_value or not time_value:
                return self.bad("Informe data e horário.")
            conn = db()
            execute(
                conn,
                """
                INSERT INTO extra_slots (slot_date, slot_time, note)
                VALUES (?, ?, ?)
                ON CONFLICT(slot_date, slot_time) DO NOTHING
                """,
                (date_value, time_value, payload.get("note", "").strip()),
            )
            conn.commit()
            conn.close()
            admin_log(f"horário extra criado: {date_value} {time_value}")
            return self.json({"ok": True}, 201)

        self.send_error(404)

    def route_patch(self, parsed):
        if parsed.path.startswith("/api/integration/v1/"):
            return self.route_integration_patch(parsed)
        if not self.require_auth():
            return
        try:
            payload = parse_json(self)
        except json.JSONDecodeError:
            return self.bad("JSON inválido.")
        parts = parsed.path.strip("/").split("/")
        if parsed.path == "/api/admin/piercing-config":
            policy = payload.get("policy", {})
            aftercare = payload.get("aftercare", {})
            services = payload.get("services", [])
            try:
                minimum_age = int(policy.get("minimum_age", 0))
            except (TypeError, ValueError):
                return self.bad("Idade mínima inválida.")
            if minimum_age < 0 or minimum_age > 17:
                return self.bad("A idade mínima geral deve estar entre 0 e 17 anos.")
            required_text = ["term_version", "term_content", "policy_version", "policy_content"]
            if any(not str(policy.get(key, "")).strip() for key in required_text):
                return self.bad("Informe os textos e as versões atuais do termo e da política.")
            general = aftercare.get("general", {})
            specific = aftercare.get("specific", {})
            if not isinstance(general, dict) or not isinstance(specific, dict):
                return self.bad("Configuração de cuidados inválida.")
            allowed_policies = {"guardian_required", "minors_allowed", "adult_only"}
            conn = db()
            try:
                settings_to_save = {
                    "piercing_minimum_age": str(minimum_age),
                    "minor_document_check": "true" if bool(policy.get("document_check", True)) else "false",
                    "minor_policy_version": str(policy["policy_version"]).strip(),
                    "minor_policy_content": str(policy["policy_content"]).strip(),
                    "piercing_term_version": str(policy["term_version"]).strip(),
                    "piercing_term_content": str(policy["term_content"]).strip(),
                    "aftercare_general": json.dumps(general, ensure_ascii=False),
                    "aftercare_specific": json.dumps(specific, ensure_ascii=False),
                }
                for key, value in settings_to_save.items():
                    set_setting_value(conn, key, value)
                for item in services:
                    try:
                        service_id = int(item.get("id"))
                    except (TypeError, ValueError):
                        return self.bad("Serviço de piercing inválido.")
                    minor_policy = str(item.get("minor_policy", ""))
                    category = re.sub(r"[^a-z0-9_-]", "", str(item.get("aftercare_category", "")).lower())[:60]
                    if minor_policy not in allowed_policies or not category:
                        return self.bad("Revise a política e a categoria de cuidados dos serviços.")
                    execute(conn, """
                        UPDATE services SET minor_policy = ?, aftercare_category = ?
                        WHERE id = ? AND catalog_key LIKE ?
                    """, (minor_policy, category, service_id, "piercing-%"))
                conn.commit()
                admin_log("configurações de Body Piercing atualizadas")
                return self.json({"ok": True})
            finally:
                conn.close()
        if len(parts) == 4 and parts[:3] == ["api", "admin", "catalog"]:
            item_key = parts[3]
            default = next((item for item in CATALOG_DEFAULTS if item["key"] == item_key), None)
            if not default:
                return self.bad("Item do catálogo não encontrado.", 404)

            name = str(payload.get("name", "")).strip()
            price_label_value = str(payload.get("price_label", "")).strip()
            duration_label_value = str(payload.get("duration_label", "")).strip()
            category_value = str(payload.get("category", default.get("category", ""))).strip()
            description_value = str(payload.get("description", default.get("description", ""))).strip()
            active_value = bool(payload.get("active", True))
            if not name:
                return self.bad("Informe o nome do serviço.")
            if not price_label_value:
                return self.bad("Informe o valor do serviço.")
            if not duration_label_value:
                return self.bad("Informe o tempo de duração.")

            conn = db()
            try:
                if default.get("bookable", True):
                    price_cents = price_cents_from_label(price_label_value)
                    if price_cents is None:
                        return self.bad("Informe um valor válido. Exemplo: R$ 90.")
                    duration_match = re.search(r"\d+", duration_label_value)
                    if not duration_match:
                        return self.bad("Informe a duração em minutos. Exemplo: 90 min.")
                    duration_minutes = int(duration_match.group(0))
                    if duration_minutes < 15 or duration_minutes > 480:
                        return self.bad("Informe uma duração entre 15 e 480 minutos.")
                    execute(
                        conn,
                        """
                        UPDATE services
                        SET name = ?, price_cents = ?, duration_minutes = ?, description = ?, active = ?
                        WHERE catalog_key = ?
                        """,
                        (name, price_cents, duration_minutes, description_value, 1 if active_value else 0, item_key),
                    )
                    overrides = catalog_overrides(conn)
                    current = overrides.get(item_key, {}) if isinstance(overrides.get(item_key), dict) else {}
                    current.update({"category": category_value})
                    overrides[item_key] = current
                    set_setting_value(conn, "catalog_overrides", json.dumps(overrides, ensure_ascii=False))
                else:
                    overrides = catalog_overrides(conn)
                    current = overrides.get(item_key, {}) if isinstance(overrides.get(item_key), dict) else {}
                    current.update(
                        {
                            "name": name,
                            "price_label": price_label_value,
                            "duration_label": duration_label_value,
                            "category": category_value,
                            "description": description_value,
                        }
                    )
                    overrides[item_key] = current
                    set_setting_value(conn, "catalog_overrides", json.dumps(overrides, ensure_ascii=False))
                conn.commit()
                updated = next((item for item in admin_catalog() if item["key"] == item_key), None)
                return self.json({"item": updated})
            except Exception as exc:
                if exc.__class__.__name__ not in ["IntegrityError", "UniqueViolation"]:
                    raise
                return self.bad("Já existe um serviço com esse nome.", 409)
            finally:
                conn.close()

        if len(parts) == 4 and parts[:3] == ["api", "admin", "services"]:
            try:
                service_id = int(parts[3])
                name = str(payload.get("name", "")).strip()
                price_cents = int(payload.get("price_cents", -1))
            except (TypeError, ValueError):
                return self.bad("Dados do serviço inválidos.")

            if not name:
                return self.bad("Informe o nome do serviço.")
            if price_cents < 0:
                return self.bad("Informe um valor válido.")

            conn = db()
            try:
                current = execute(
                    conn,
                    "SELECT id FROM services WHERE id = ?",
                    (service_id,),
                ).fetchone()
                if not current:
                    return self.bad("Serviço não encontrado.", 404)
                execute(
                    conn,
                    """
                    UPDATE services
                    SET name = ?, price_cents = ?
                    WHERE id = ?
                    """,
                    (name, price_cents, service_id),
                )
                conn.commit()
                updated = execute(
                    conn,
                    "SELECT * FROM services WHERE id = ?",
                    (service_id,),
                ).fetchone()
                service = row_dict(updated)
                service["price_label"] = price_label(service["price_cents"])
                return self.json({"service": service})
            except Exception as exc:
                if exc.__class__.__name__ not in ["IntegrityError", "UniqueViolation"]:
                    raise
                return self.bad("Já existe um serviço com esse nome.", 409)
            finally:
                conn.close()

        if len(parts) == 4 and parts[:3] == ["api", "admin", "weekly-hours"]:
            try:
                hour_id = int(parts[3])
                start_time = str(payload.get("start_time", "")).strip()
                end_time = str(payload.get("end_time", "")).strip()
                slot_minutes = int(payload.get("slot_minutes", 90))
                active = 1 if bool(payload.get("active", True)) else 0
            except (TypeError, ValueError):
                return self.bad("Dados do horário inválidos.")
            if not start_time or not end_time:
                return self.bad("Informe início e fim do atendimento.")
            if slot_minutes < 15 or slot_minutes > 1440:
                return self.bad("O intervalo deve ter entre 15 e 1440 minutos.")
            conn = db()
            try:
                current = execute(conn, "SELECT id FROM weekly_hours WHERE id = ?", (hour_id,)).fetchone()
                if not current:
                    return self.bad("Horário de atendimento não encontrado.", 404)
                execute(
                    conn,
                    """
                    UPDATE weekly_hours
                    SET start_time = ?, end_time = ?, slot_minutes = ?, active = ?
                    WHERE id = ?
                    """,
                    (start_time, end_time, slot_minutes, active, hour_id),
                )
                conn.commit()
                admin_log(f"horário semanal atualizado: #{hour_id}")
                updated = execute(conn, "SELECT * FROM weekly_hours WHERE id = ?", (hour_id,)).fetchone()
                return self.json({"hour": row_dict(updated)})
            finally:
                conn.close()

        if len(parts) == 4 and parts[:3] == ["api", "admin", "appointments"]:
            appointment_id = int(parts[3])
            conn = db()
            try:
                current = execute(
                    conn,
                    """
                    SELECT a.*, c.name AS client_name, c.phone AS client_phone, c.neighborhood AS client_neighborhood
                    FROM appointments a
                    JOIN clients c ON c.id = a.client_id
                    WHERE a.id = ?
                    """,
                    (appointment_id,),
                ).fetchone()
                if not current:
                    return self.bad("Agendamento não encontrado.", 404)

                status = str(payload.get("status", current["status"]))
                if status not in ["Pendente", "Confirmado", "Cancelado", "Concluído"]:
                    return self.bad("Status inválido.")

                service_id = int(payload.get("service_id", current["service_id"]))
                date_value = str(payload.get("date", current["appointment_date"])).strip()
                time_value = str(payload.get("time", current["appointment_time"])).strip()
                notes = str(payload.get("notes", current["notes"] or "")).strip()
                client_name = str(payload.get("client_name", current["client_name"])).strip()
                client_phone = phone_digits(payload.get("client_phone", current["client_phone"]))
                client_neighborhood = str(payload.get("client_neighborhood", current["client_neighborhood"] or "")).strip()
                charged_price_cents = current["charged_price_cents"]
                if "price" in payload:
                    charged_price_cents = price_cents_from_label(payload.get("price"))
                    if charged_price_cents is None:
                        return self.bad("Informe um valor válido para o serviço.")

                if not client_name:
                    return self.bad("Informe o nome da cliente.")
                if not valid_phone(client_phone):
                    return self.bad("Informe um WhatsApp válido com DDD.")
                if not parse_date(date_value):
                    return self.bad("Informe uma data válida.")
                if not time_value:
                    return self.bad("Informe um horário.")

                service = execute(
                    conn,
                    "SELECT id, duration_minutes FROM services WHERE id = ? AND active = 1",
                    (service_id,),
                ).fetchone()
                if not service:
                    return self.bad("Serviço inválido.")

                lock_appointment_day(conn, str(current["appointment_date"]))
                if date_value != str(current["appointment_date"]):
                    lock_appointment_day(conn, date_value)
                if status != "Cancelado" and appointment_conflicts(
                    conn, date_value, time_value, service["duration_minutes"], appointment_id
                ):
                    return self.bad("Novo período indisponível.", 409)

                execute(
                    conn,
                    """
                    UPDATE clients
                    SET name = ?, phone = ?, neighborhood = ?
                    WHERE id = ?
                    """,
                    (client_name, client_phone, client_neighborhood, current["client_id"]),
                )
                execute(
                    conn,
                    """
                    UPDATE appointments
                    SET service_id = ?, appointment_date = ?, appointment_time = ?, notes = ?, status = ?, charged_price_cents = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (service_id, date_value, time_value, notes, status, charged_price_cents, appointment_id),
                )
                set_appointment_services(conn, appointment_id, [service_id])
                conn.commit()
                admin_log(f"agendamento atualizado: #{appointment_id} {status} {date_value} {time_value}")
                return self.json({"appointment": appointment_payload(appointment_id)})
            except Exception as exc:
                if exc.__class__.__name__ not in ["IntegrityError", "UniqueViolation"]:
                    raise
                return self.bad("Conflito ao salvar: horário ocupado ou telefone já cadastrado.", 409)
            finally:
                conn.close()
        self.send_error(404)

    def route_integration_patch(self, parsed):
        if not self.require_integration_auth():
            return
        parts = parsed.path.strip("/").split("/")
        if len(parts) != 5 or parts[:4] != ["api", "integration", "v1", "appointments"]:
            return self.send_error(404)
        try:
            appointment_id = int(parts[4])
            payload = parse_json(self)
        except (TypeError, ValueError, json.JSONDecodeError):
            return self.bad("Dados do agendamento inválidos.")
        conn = db()
        try:
            current = execute(
                conn,
                """
                SELECT a.*, c.name AS client_name, c.phone AS client_phone,
                       c.neighborhood AS client_neighborhood
                FROM appointments a
                JOIN clients c ON c.id = a.client_id
                WHERE a.id = ?
                """,
                (appointment_id,),
            ).fetchone()
            if not current:
                return self.bad("Agendamento não encontrado.", 404)
            status = normalized_appointment_status(payload.get("status", current["status"]))
            date_value = str(payload.get("date", payload.get("appointment_date", current["appointment_date"]))).strip()
            time_value = str(payload.get("time", payload.get("appointment_time", current["appointment_time"]))).strip()[:5]
            notes = str(payload.get("notes", current["notes"] or "")).strip()
            if not parse_date(date_value):
                return self.bad("Informe uma data válida.")
            try:
                dt.datetime.strptime(time_value, "%H:%M")
            except ValueError:
                return self.bad("Informe um horário válido.")
            existing_services = appointment_service_rows(conn, appointment_id)
            service_values = self.integration_service_ids(payload, current["service_id"])
            if "service_ids" not in payload and "services" not in payload and "service_id" not in payload:
                service_values = [item["id"] for item in existing_services] or [current["service_id"]]
            selection = service_selection(conn, service_values)
            lock_appointment_day(conn, str(current["appointment_date"]))
            if date_value != str(current["appointment_date"]):
                lock_appointment_day(conn, date_value)
            if status != "Cancelado" and appointment_conflicts(
                conn, date_value, time_value, selection["duration_minutes"], appointment_id
            ):
                return self.bad("Esse período não está mais disponível.", 409)
            client_payload = payload.get("client", {}) if isinstance(payload.get("client"), dict) else {}
            client_name = str(client_payload.get("name", payload.get("client_name", current["client_name"]))).strip()
            client_phone = phone_digits(client_payload.get("phone", payload.get("client_phone", current["client_phone"])))
            neighborhood = str(client_payload.get(
                "neighborhood", payload.get("client_neighborhood", current["client_neighborhood"] or "")
            )).strip()
            if not client_name or not valid_phone(client_phone):
                return self.bad("Informe nome e WhatsApp válidos para a cliente.")
            price_value = payload.get("price_cents", current["charged_price_cents"])
            if price_value is None:
                price_value = selection["price_cents"]
            try:
                price_cents = int(price_value)
            except (TypeError, ValueError):
                return self.bad("Informe um valor válido em centavos.")
            if price_cents < 0:
                return self.bad("Informe um valor válido em centavos.")
            execute(
                conn,
                """
                INSERT INTO clients (name, phone, neighborhood)
                VALUES (?, ?, ?)
                ON CONFLICT(phone) DO UPDATE SET
                    name = excluded.name,
                    neighborhood = CASE WHEN excluded.neighborhood != ''
                        THEN excluded.neighborhood ELSE clients.neighborhood END
                """,
                (client_name, client_phone, neighborhood),
            )
            selected_client = execute(
                conn, "SELECT id FROM clients WHERE phone = ?", (client_phone,)
            ).fetchone()
            execute(
                conn,
                """
                UPDATE appointments
                SET service_id = ?, client_id = ?, appointment_date = ?, appointment_time = ?, notes = ?,
                    status = ?, charged_price_cents = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    selection["services"][0]["id"], selected_client["id"], date_value, time_value, notes,
                    status, price_cents, appointment_id,
                ),
            )
            set_appointment_services(
                conn, appointment_id, [service["id"] for service in selection["services"]]
            )
            conn.commit()
            return self.json({"appointment": self.integration_appointment_response(conn, appointment_id)})
        except ValueError as exc:
            conn.rollback()
            return self.bad(str(exc))
        except Exception as exc:
            conn.rollback()
            if exc.__class__.__name__ in ["IntegrityError", "UniqueViolation"]:
                return self.bad("Conflito ao salvar: horário ocupado ou telefone já cadastrado.", 409)
            raise
        finally:
            conn.close()

    def route_delete(self, parsed):
        if parsed.path.startswith("/api/integration/v1/"):
            return self.route_integration_delete(parsed)
        if not self.require_auth():
            return
        parts = parsed.path.strip("/").split("/")
        conn = db()
        try:
            if len(parts) == 4 and parts[:3] == ["api", "admin", "blocked-days"]:
                execute(conn, "DELETE FROM blocked_days WHERE id = ?", (int(parts[3]),))
                conn.commit()
                admin_log(f"bloqueio de dia removido: #{parts[3]}")
                return self.json({"ok": True})
            if len(parts) == 4 and parts[:3] == ["api", "admin", "blocked-slots"]:
                execute(conn, "DELETE FROM blocked_slots WHERE id = ?", (int(parts[3]),))
                conn.commit()
                admin_log(f"bloqueio de horário removido: #{parts[3]}")
                return self.json({"ok": True})
            if len(parts) == 4 and parts[:3] == ["api", "admin", "extra-slots"]:
                execute(conn, "DELETE FROM extra_slots WHERE id = ?", (int(parts[3]),))
                conn.commit()
                admin_log(f"horário extra removido: #{parts[3]}")
                return self.json({"ok": True})
            if len(parts) == 4 and parts[:3] == ["api", "admin", "appointments"]:
                appointment_id = int(parts[3])
                execute(conn, "DELETE FROM reschedule_requests WHERE appointment_id = ?", (appointment_id,))
                execute(conn, "DELETE FROM piercing_consents WHERE appointment_id = ?", (appointment_id,))
                execute(conn, "DELETE FROM appointments WHERE id = ?", (appointment_id,))
                conn.commit()
                admin_log(f"agendamento excluído: #{appointment_id}")
                return self.json({"ok": True})
            if len(parts) == 4 and parts[:3] == ["api", "admin", "clients"]:
                try:
                    client_id = int(parts[3])
                except ValueError:
                    return self.bad("Cliente inválida.")
                client = execute(
                    conn,
                    "SELECT id, name FROM clients WHERE id = ?",
                    (client_id,),
                ).fetchone()
                if not client:
                    return self.bad("Cliente não encontrada.", 404)
                appointments_total = execute(
                    conn,
                    "SELECT COUNT(*) AS total FROM appointments WHERE client_id = ?",
                    (client_id,),
                ).fetchone()["total"]
                if appointments_total:
                    return self.bad(
                        "Esta cliente possui agendamentos. Exclua os agendamentos vinculados antes de apagar o cadastro.",
                        409,
                    )
                execute(conn, "DELETE FROM clients WHERE id = ?", (client_id,))
                conn.commit()
                admin_log(f"cadastro de cliente excluído: #{client_id}")
                return self.json({"ok": True})
            self.send_error(404)
        finally:
            conn.close()

    def route_integration_delete(self, parsed):
        if not self.require_integration_auth():
            return
        parts = parsed.path.strip("/").split("/")
        if len(parts) == 5 and parts[:4] == ["api", "integration", "v1", "blocked-slots"]:
            try:
                blocked_slot_id = int(parts[4])
            except ValueError:
                return self.bad("Bloqueio inválido.")
            conn = db()
            try:
                execute(conn, "DELETE FROM blocked_slots WHERE id = ?", (blocked_slot_id,))
                conn.commit()
                return self.json({"ok": True})
            finally:
                conn.close()
        self.send_error(404)


if __name__ == "__main__":
    validate_config()
    init_db()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Studio LR rodando em http://{HOST}:{PORT}")
    server.serve_forever()
