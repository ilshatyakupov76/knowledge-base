from fastapi import FastAPI, Depends, Query, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship, Session
from rapidfuzz import fuzz
from typing import List, Optional

DATABASE_URL = "sqlite:///./knowledge_base.db"

engine = create_engine(
    DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

app = FastAPI(title="База знаний проектов системного интегратора")
templates = Jinja2Templates(directory="templates")


# =========================
# Модели БД
# =========================
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    industry = Column(String, nullable=False)
    platform = Column(String, nullable=False)
    product = Column(String, nullable=False)

    functionalities = relationship(
        "Functionality",
        back_populates="project",
        cascade="all, delete-orphan"
    )


class Functionality(Base):
    __tablename__ = "functionalities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    analysis_effort = Column(Float, nullable=False, default=0)
    development_effort = Column(Float, nullable=False, default=0)
    testing_effort = Column(Float, nullable=False, default=0)
    tech_stack = Column(String, nullable=False)

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    project = relationship("Project", back_populates="functionalities")


# =========================
# Dependency
# =========================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =========================
# Seed
# =========================
def seed_data(db: Session):
    if db.query(Project).count() > 0:
        return

    project1 = Project(
        name="Автоматизация контакт-центра фармацевтической компании",
        industry="Фармацевтика",
        platform="Bitrix24",
        product="Колл-центр",
        functionalities=[
            Functionality(
                name="Учет рабочего времени операторов колл-центра",
                description="Учет смен, перерывов, отклонений от графика и фактической занятости.",
                analysis_effort=24,
                development_effort=60,
                testing_effort=20,
                tech_stack="PHP"
            ),
            Functionality(
                name="Аналитические отчеты для руководителя колл-центра",
                description="Отчеты по KPI операторов, пропущенным обращениям и SLA.",
                analysis_effort=16,
                development_effort=48,
                testing_effort=18,
                tech_stack="PHP"
            ),
            Functionality(
                name="Интеграция с бухгалтерской учетной системой",
                description="Передача данных по сотрудникам и затратам в учетную систему.",
                analysis_effort=20,
                development_effort=72,
                testing_effort=24,
                tech_stack="PHP, REST API"
            ),
        ]
    )

    project2 = Project(
        name="Service Desk для строительной группы",
        industry="Строительство",
        platform="ELMA",
        product="ServiceDesk",
        functionalities=[
            Functionality(
                name="Каталог ИТ-услуг и маршрутизация заявок",
                description="Создание каталога услуг и автоматическое распределение заявок.",
                analysis_effort=18,
                development_effort=40,
                testing_effort=16,
                tech_stack="C#, ELMA BPM"
            ),
            Functionality(
                name="Интеграция с бухгалтерской учетной системой",
                description="Обмен справочниками и документами с учетной системой.",
                analysis_effort=22,
                development_effort=65,
                testing_effort=20,
                tech_stack="C#, SOAP/REST"
            ),
            Functionality(
                name="Учет рабочего времени сотрудников поддержки",
                description="Фиксация времени по заявкам и внутренним работам.",
                analysis_effort=14,
                development_effort=36,
                testing_effort=14,
                tech_stack="C#, ELMA BPM"
            ),
        ]
    )

    project3 = Project(
        name="CRM для нефтеперерабатывающей компании",
        industry="Нефтепереработка",
        platform="BPMSoft",
        product="CRM",
        functionalities=[
            Functionality(
                name="Аналитические отчеты для руководителя отдела продаж",
                description="Воронка продаж, конверсия, прогноз выполнения плана.",
                analysis_effort=20,
                development_effort=55,
                testing_effort=18,
                tech_stack="C#, SQL"
            ),
            Functionality(
                name="Интеграция с бухгалтерской учетной системой",
                description="Синхронизация контрагентов, счетов и статусов оплат.",
                analysis_effort=26,
                development_effort=80,
                testing_effort=28,
                tech_stack=".NET, REST API"
            ),
            Functionality(
                name="Учет активности менеджеров",
                description="Контроль звонков, встреч, задач и откликов клиентов.",
                analysis_effort=15,
                development_effort=42,
                testing_effort=15,
                tech_stack="C#, BPMSoft"
            ),
        ]
    )

    db.add_all([project1, project2, project3])
    db.commit()


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_data(db)
    finally:
        db.close()


# =========================
# Утилиты
# =========================
def calc_match_score(query: str, candidate: str) -> int:
    query = query.strip().lower()
    candidate = candidate.strip().lower()

    if not query or not candidate:
        return 0

    scores = [
        fuzz.ratio(query, candidate),
        fuzz.partial_ratio(query, candidate),
        fuzz.token_sort_ratio(query, candidate),
        fuzz.token_set_ratio(query, candidate),
    ]
    return int(max(scores))


def project_to_dict(project: Project):
    return {
        "id": project.id,
        "name": project.name,
        "industry": project.industry,
        "platform": project.platform,
        "product": project.product,
        "functionalities": [
            {
                "id": f.id,
                "name": f.name,
                "description": f.description,
                "analysis_effort": f.analysis_effort,
                "development_effort": f.development_effort,
                "testing_effort": f.testing_effort,
                "tech_stack": f.tech_stack,
            }
            for f in project.functionalities
        ]
    }


# =========================
# Страницы
# =========================
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request, db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.id.desc()).all()
    return templates.TemplateResponse(
        "admin.html",
        {
            "request": request,
            "projects": projects
        }
    )


# =========================
# API поиска
# =========================
@app.get("/api/search")
def search_functionality(
    query: str = Query(..., min_length=2),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db)
):
    functionalities: List[Functionality] = db.query(Functionality).all()
    matches = []

    for func in functionalities:
        score = calc_match_score(query, func.name)
        if score >= 55:
            matches.append({
                "match_score": score,
                "functionality_id": func.id,
                "functionality_name": func.name,
                "functionality_description": func.description,
                "analysis_effort": func.analysis_effort,
                "development_effort": func.development_effort,
                "testing_effort": func.testing_effort,
                "tech_stack": func.tech_stack,
                "project": {
                    "id": func.project.id,
                    "name": func.project.name,
                    "industry": func.project.industry,
                    "platform": func.project.platform,
                    "product": func.project.product,
                }
            })

    matches.sort(key=lambda x: x["match_score"], reverse=True)

    return {
        "query": query,
        "count": len(matches[:limit]),
        "results": matches[:limit]
    }


# =========================
# API проектов
# =========================
@app.get("/api/projects")
def get_projects(db: Session = Depends(get_db)):
    projects = db.query(Project).order_by(Project.id.desc()).all()
    return [project_to_dict(p) for p in projects]


@app.get("/api/projects/{project_id}")
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")
    return project_to_dict(project)


# =========================
# CRUD проектов
# =========================
@app.post("/projects/create")
def create_project(
    name: str = Form(...),
    industry: str = Form(...),
    platform: str = Form(...),
    product: str = Form(...),
    db: Session = Depends(get_db)
):
    project = Project(
        name=name.strip(),
        industry=industry.strip(),
        platform=platform.strip(),
        product=product.strip(),
    )
    db.add(project)
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@app.post("/projects/{project_id}/update")
def update_project(
    project_id: int,
    name: str = Form(...),
    industry: str = Form(...),
    platform: str = Form(...),
    product: str = Form(...),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")

    project.name = name.strip()
    project.industry = industry.strip()
    project.platform = platform.strip()
    project.product = product.strip()

    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@app.post("/projects/{project_id}/delete")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")

    db.delete(project)
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


# =========================
# CRUD функциональностей
# =========================
@app.post("/projects/{project_id}/functionalities/create")
def create_functionality(
    project_id: int,
    name: str = Form(...),
    description: str = Form(""),
    analysis_effort: float = Form(...),
    development_effort: float = Form(...),
    testing_effort: float = Form(...),
    tech_stack: str = Form(...),
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Проект не найден")

    functionality = Functionality(
        name=name.strip(),
        description=description.strip(),
        analysis_effort=analysis_effort,
        development_effort=development_effort,
        testing_effort=testing_effort,
        tech_stack=tech_stack.strip(),
        project_id=project_id
    )

    db.add(functionality)
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@app.post("/functionalities/{functionality_id}/update")
def update_functionality(
    functionality_id: int,
    name: str = Form(...),
    description: str = Form(""),
    analysis_effort: float = Form(...),
    development_effort: float = Form(...),
    testing_effort: float = Form(...),
    tech_stack: str = Form(...),
    db: Session = Depends(get_db)
):
    functionality = db.query(Functionality).filter(Functionality.id == functionality_id).first()
    if not functionality:
        raise HTTPException(status_code=404, detail="Функциональность не найдена")

    functionality.name = name.strip()
    functionality.description = description.strip()
    functionality.analysis_effort = analysis_effort
    functionality.development_effort = development_effort
    functionality.testing_effort = testing_effort
    functionality.tech_stack = tech_stack.strip()

    db.commit()
    return RedirectResponse(url="/admin", status_code=303)


@app.post("/functionalities/{functionality_id}/delete")
def delete_functionality(functionality_id: int, db: Session = Depends(get_db)):
    functionality = db.query(Functionality).filter(Functionality.id == functionality_id).first()
    if not functionality:
        raise HTTPException(status_code=404, detail="Функциональность не найдена")

    db.delete(functionality)
    db.commit()
    return RedirectResponse(url="/admin", status_code=303)