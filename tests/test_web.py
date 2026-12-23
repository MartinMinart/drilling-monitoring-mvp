"""Тесты веб-дашборда: T-W1..T-W9."""
import re
from datetime import date

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.models import Equipment, MaintenanceTask, Measurement
from app.models.task import STATUS_CREATED

API_HEADERS = {"X-API-Key": get_settings().api_key}
PRESSURE_CRIT = 29.5


@pytest.fixture(autouse=True)
def _reset_demo_cooldown():
    """Сбросить глобальный cooldown UI-демо и состояние симулятора перед тестом."""
    from app.services.simulator import reset_simulator_state
    from app.web import dashboard as web_dashboard

    web_dashboard.reset_demo_cooldown()
    reset_simulator_state()
    yield
    web_dashboard.reset_demo_cooldown()
    reset_simulator_state()


def _add_crit_measurement(
    client, equipment_id=1, parameter="pressure_discharge", value=PRESSURE_CRIT
):
    response = client.post(
        "/api/measurements",
        json={"equipment_id": equipment_id, "parameter": parameter, "value": value},
        headers=API_HEADERS,
    )
    assert response.status_code == 201
    return response.json()


def test_dashboard_page(client, seed_minimal):
    """T-W1: /dashboard — 200, заголовок, таблица и demo-кнопки."""
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "Дашборд" in body
    assert 'id="equipment-table"' in body
    assert 'hx-post="/dashboard/demo/accident"' in body
    assert 'hx-post="/dashboard/demo/reset"' in body
    assert "Смоделировать аварию" in body
    assert "Нажмите на модель или кнопку «Карточка»" in body
    # T-W1 (6.5a): опрос только на видимой вкладке + role у статуса демо
    assert "document.visibilityState==='visible'" in body
    assert 'role="status"' in body
    # Stage 8.4: ручной шаг симулятора и подсказка про 2 минуты
    assert 'hx-post="/dashboard/demo/step"' in body
    assert "Следующий шаг" in body
    assert (
        "Статусы обновляются раз в 2 минуты (или по кнопке). "
        "Доступно раз в 10 секунд."
    ) in body


def test_dashboard_table_fragment(client, seed_minimal):
    """T-W2: /dashboard/table — партиал с моделями насосов и бейджами."""
    response = client.get("/dashboard/table")
    assert response.status_code == 200
    body = response.text
    assert "УНБТ-950L" in body
    assert "Derrick Premium 250" in body
    assert "Модель" in body
    assert "Тип / роль" in body
    assert "Буровой насос" in body
    assert "Питающий насос" in body
    assert "Нет данных" in body
    assert "badge-unknown" in body
    assert 'title="Нет данных — ' in body
    assert "/equipment/1" in body


def test_equipment_card(client, seed_minimal):
    """T-W3: /equipment/1 — паспорт, история ТО и блок графика с данными."""
    _add_crit_measurement(client)
    response = client.get("/equipment/1")
    assert response.status_code == 200
    body = response.text
    assert "Паспорт" in body
    assert "INV-001" in body
    assert "История ТО" in body
    assert "Буровой насос" in body
    assert "роль: Основной" in body
    assert "Давление нагнетания" in body
    assert 'id="trend-chart"' in body
    assert 'id="chart-data"' in body
    assert "Назад к дашборду" in body
    assert "Выберите параметр и период" in body
    assert 'id="period-select"' in body
    assert "24 часа" in body
    assert "7 дней" in body
    assert "30 дней" in body


def test_equipment_card_404(client, seed_minimal):
    """T-W9: неизвестная карточка → HTML-404 со ссылкой на дашборд."""
    response = client.get("/equipment/999")
    assert response.status_code == 404
    assert "text/html" in response.headers["content-type"]
    assert "Не найдено" in response.text
    assert 'href="/dashboard"' in response.text


def test_equipment_card_without_measurements(client, seed_minimal):
    """T-W14: без измерений карточка показывает текст, а не пустой график."""
    response = client.get("/equipment/2")
    assert response.status_code == 200
    assert "Нет измерений за период" in response.text


def test_demo_accident_creates_crit_and_task(client, db_session, seed_minimal):
    """T-W4: авария из UI → бейдж «Критично», crit в API и открытая задача."""
    response = client.post("/dashboard/demo/accident")
    assert response.status_code == 200
    assert "Критично" in response.text
    assert response.headers.get("HX-Trigger") == "tasks-changed"

    statuses = client.get("/api/dashboard/status").json()
    row = next(item for item in statuses if item["id"] == 1)
    assert row["status"] == "crit"
    assert "pressure_discharge" in row["critical_params"]

    task = db_session.scalar(
        select(MaintenanceTask).where(
            MaintenanceTask.equipment_id == 1,
            MaintenanceTask.parameter == "pressure_discharge",
        )
    )
    assert task is not None
    assert task.status == STATUS_CREATED
    measurement = db_session.scalar(
        select(Measurement).where(
            Measurement.equipment_id == 1,
            Measurement.parameter == "pressure_discharge",
        )
    )
    assert measurement is not None
    assert measurement.value == 29.5


def test_demo_reset_clears_data(client, db_session):
    """T-W5: сброс демо → задачи очищены, измерения пересеяны, все статусы ok."""
    from app.services.seed import seed_if_empty
    from app.web import dashboard as web_dashboard

    seed_if_empty(db_session)
    assert client.post("/dashboard/demo/accident").status_code == 200
    assert client.get("/api/tasks").json() != []
    web_dashboard.reset_demo_cooldown()  # имитируем истёкшие 10 секунд

    response = client.post("/dashboard/demo/reset")
    assert response.status_code == 200
    assert "Нет данных" not in response.text

    assert db_session.scalars(select(Measurement)).all() != []
    assert db_session.scalars(select(MaintenanceTask)).all() == []
    statuses = client.get("/api/dashboard/status").json()
    assert [item["status"] for item in statuses] == ["ok"] * 5
    assert client.get("/api/tasks").json() == []


def test_demo_cooldown_blocks_second_action(client, db_session, seed_minimal):
    """T-W6: второй POST аварии раньше 10 с → 429, второго измерения нет."""
    page = client.get("/dashboard")
    assert "Подождите: демо-действие доступно раз в 10 секунд" not in page.text
    assert "5000" in page.text

    first = client.post("/dashboard/demo/accident")
    assert first.status_code == 200

    second = client.post("/dashboard/demo/accident")
    assert second.status_code == 429
    assert "Подождите: демо-действие доступно раз в 10 секунд" in second.text

    measurements = db_session.scalars(select(Measurement)).all()
    assert len(measurements) == 1


def test_demo_disabled_returns_404(client, seed_minimal, monkeypatch):
    """T-W7: DEMO_MODE=false → UI-демо отвечает 404."""
    monkeypatch.setattr(get_settings(), "demo_mode", False)

    assert client.post("/dashboard/demo/accident").status_code == 404
    assert client.post("/dashboard/demo/reset").status_code == 404
    assert client.post("/dashboard/demo/step").status_code == 404


def test_equipment_api_status_matches_dashboard(client, seed_minimal):
    """T-W8: GET /api/equipment/{id} отдаёт crit после crit-измерения."""
    _add_crit_measurement(client)

    cards = client.get("/api/equipment").json()
    row = next(item for item in cards if item["id"] == 1)
    assert row["status"] == "crit"

    card = client.get("/api/equipment/1").json()
    assert card["status"] == "crit"


def test_reset_restores_maintenance_history(client, seed_minimal):
    """T-W10: после сброса демо история ТО восстанавливается из синтетики."""
    before = client.get("/equipment/1").text
    assert "История ТО" in before

    assert client.post("/dashboard/demo/reset").status_code == 200

    after = client.get("/equipment/1").text
    assert "Нет записей" not in after


def test_dashboard_demo_strip_and_meta(client, seed_minimal):
    """T-W11: HMI-шапка, тестовый контур и примечание про 10 секунд."""
    body = client.get("/dashboard").text
    assert "ТЕСТОВЫЙ КОНТУР" in body
    assert "Доступно раз в 10 секунд" in body
    assert "БУ Северная-7 · Насосный блок" in body
    assert "VSAT (демо)" in body


def test_dashboard_events_log(client, seed_minimal):
    """T-W12: журнал событий отдаёт колонки и события после аварии."""
    assert client.post("/dashboard/demo/accident").status_code == 200

    response = client.get("/dashboard/events")
    assert response.status_code == 200
    body = response.text
    assert "Время (UTC)" in body
    assert "Оборудование" in body
    assert "Событие" in body
    assert "Уровень" in body
    assert "Создана задача" in body
    assert "Критично: Давление нагнетания" in body
    assert "event-crit" in body


def test_theme_toggle_present(client, seed_minimal):
    """T-W13: светлая тема по умолчанию, кнопка и localStorage-переключатель."""
    body = client.get("/dashboard").text
    assert 'data-theme="light"' in body
    assert 'id="theme-toggle"' in body
    assert "localStorage" in body
    assert "Переключить тему" in body


def test_theme_toggle_is_visible_and_unique(client, seed_minimal):
    """T-W15: один видимый переключатель темы с localStorage-скриптом."""
    body = client.get("/dashboard").text
    assert body.count('id="theme-toggle"') == 1
    assert 'class="btn btn-theme"' in body
    assert 'aria-label="Переключить тему"' in body
    assert "localStorage.setItem" in body
    assert "document.documentElement.dataset.theme" in body


def test_stylesheet_defines_light_and_dark_themes(client, seed_minimal):
    """T-W16: CSS содержит светлую палитру и тёмную через data-theme."""
    response = client.get("/static/style.css")
    assert response.status_code == 200
    css = response.text
    assert "--bg: #ECEFF1" in css
    assert "--table-bg: #FFFFFF" in css
    assert '[data-theme="dark"]' in css
    assert "--bg: #121A21" in css
    assert "--table-bg: #1B262E" in css
    assert "font-variant-numeric: tabular-nums" in css


def test_events_log_is_themed_without_inline_styles(client, seed_minimal):
    """T-W17: журнал событий — класс events-log, без inline background/color."""
    assert client.post("/dashboard/demo/accident").status_code == 200

    body = client.get("/dashboard/events").text
    assert "events-log" in body
    assert 'style="background' not in body
    assert 'style="color' not in body
    assert 'style="font-size' not in body
    assert "event-crit" in body


def test_dashboard_tables_have_no_inline_styles(client, seed_minimal):
    """T-W18: на дашборде нет inline-стилей таблиц и есть HMI-метаданные."""
    assert client.post("/dashboard/demo/accident").status_code == 200
    body = client.get("/dashboard").text
    assert 'style="background' not in body
    assert 'style="color' not in body
    assert 'style="font-size' not in body
    assert "ТЕСТОВЫЙ КОНТУР · DEMO_MODE" in body
    assert "обновлено 0 с назад" in body
    assert "нет свежих данных" in body
    assert "mini-scale" in body


def test_equipment_card_period_switch(client, seed_minimal):
    """T-W19: ?period=day|week|month управляет окном графика."""
    _add_crit_measurement(client)

    day = client.get("/equipment/1?period=day")
    assert day.status_code == 200
    assert 'value="day" selected' in day.text

    week = client.get("/equipment/1?period=week")
    assert week.status_code == 200
    assert 'value="week" selected' in week.text

    default = client.get("/equipment/1")
    assert default.status_code == 200
    assert 'value="month" selected' in default.text


def test_manual_pdfs_are_served(client, seed_minimal):
    """T-W20: три PDF-руководства отдаются как application/pdf."""
    names = (
        "pump_unbt950.pdf",
        "pump_de250.pdf",
        "pump_shn150.pdf",
    )
    for name in names:
        response = client.get(f"/static/manuals/{name}")
        assert response.status_code == 200, name
        assert response.headers["content-type"].startswith("application/pdf"), name
        assert response.content.startswith(b"%PDF"), name


def test_equipment_manual_download(client, db_session):
    """T-W21: /equipment/{id}/manual отдаёт PDF вложением."""
    from app.services.seed import seed_if_empty

    seed_if_empty(db_session)
    response = client.get("/equipment/1/manual")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")


def test_equipment_manual_missing_file_404(client, db_session, seed_minimal):
    """T-W22: если PDF нет, эндпоинт возвращает 404."""
    from app.models import DigitalPassport

    passport = db_session.scalar(
        select(DigitalPassport).where(DigitalPassport.equipment_id == 1)
    )
    passport.pdf_manual_url = "/static/manuals/missing.pdf"
    db_session.commit()
    assert client.get("/equipment/1/manual").status_code == 404

def test_landing_page_intro(client):
    """T-W23: главная — вводная о пилоте, составе блока и ссылках на дашборд/API."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert "Цифровая буровая — пилот мониторинга насосного блока" in body
    assert "УНБТ-950L" in body
    assert "Derrick Premium 250" in body
    assert "ШН-150" in body
    assert "цифровые паспорта" in body.lower()
    assert "регламенты" in body
    assert "задачи ТО" in body
    assert "process mining" in body
    assert "Перейти на дашборд" in body
    assert 'href="/dashboard"' in body
    assert 'href="/docs"' in body
    assert 'href="/health"' in body
    assert "24 ч" in body
    assert "7 дней" in body
    assert "30 дней" in body
    assert "PDF" in body
    assert "синтетические данные" in body.lower()


def test_favicon_and_og_meta(client, seed_minimal):
    """T-W24: favicon, description, Open Graph и Twitter card на страницах."""
    for path in ("/", "/dashboard"):
        response = client.get(path)
        assert response.status_code == 200
        body = response.text
        assert 'rel="icon"' in body
        assert 'type="image/svg+xml"' in body
        assert "/static/favicon.svg" in body
        assert 'name="description"' in body
        assert "Пилот мониторинга насосного блока буровой" in body
        for prop in (
            "og:title",
            "og:description",
            "og:type",
            "og:url",
            "og:image",
        ):
            assert f'property="{prop}"' in body
        assert "/static/og-image.png" in body
        assert 'name="twitter:card"' in body
        assert "summary_large_image" in body
        for name in ("twitter:title", "twitter:description", "twitter:image"):
            assert f'name="{name}"' in body

    favicon = client.get("/static/favicon.svg")
    assert favicon.status_code == 200
    assert "svg" in favicon.headers["content-type"]
    assert "<svg" in favicon.text

    og_image = client.get("/static/og-image.png")
    assert og_image.status_code == 200
    assert og_image.headers["content-type"] == "image/png"
    assert og_image.content.startswith(b"\x89PNG\r\n\x1a\n")


def test_dashboard_manual_step(client, db_session, seed_minimal):
    """T-W25: «Следующий шаг» запускает один шаг симулятора и уважает cooldown."""
    body = client.get("/dashboard").text
    assert 'hx-post="/dashboard/demo/step"' in body
    assert "Следующий шаг" in body

    response = client.post("/dashboard/demo/step")
    assert response.status_code == 200
    assert response.headers.get("HX-Trigger") == "tasks-changed"
    assert "Норма" in response.text

    statuses = client.get("/api/dashboard/status").json()
    assert [item["status"] for item in statuses] == ["ok", "ok"]

    second = client.post("/dashboard/demo/step")
    assert second.status_code == 429


def test_unknown_status_label_mentions_outage(client, seed_minimal):
    """T-W26: unknown подписан как отсутствие свежих данных из-за имитации обрыва."""
    body = client.get("/dashboard").text
    assert "нет свежих данных (имитация обрыва связи)" in body


def test_container_wider_and_adaptive(client):
    """T-W27: контейнер расширен до 1400px, адаптивный media-query сохранён."""
    response = client.get("/static/style.css")
    assert response.status_code == 200
    css = response.text
    assert "max-width: 1400px" in css
    assert "margin: 0 auto" in css
    assert "padding: 0 24px" in css
    assert "@media (max-width: 720px)" in css
    assert "width: 100%" in css



def test_landing_extended_intro_and_status_legend(client):
    """T-W28: главная - расширенный текст и блок «Как читать статусы»."""
    body = client.get("/").text
    assert "Приложение собирает данные (телеметрию/измерения)" in body
    assert "выводит графики и статусы" in body
    assert "хранит историю измерений и обслуживания" in body
    assert "техническую документацию" in body
    assert "журнал обслуживания и акты" in body
    assert "Как читать статусы" in body
    for code in ("ok", "warn", "crit", "unknown"):
        assert f"badge-status badge-{code}" in body
    assert "в пределах нормы" in body
    assert (
        "warn — параметр вышел за предупредительный порог, но не достиг критического; "
        "создаётся плановая задача."
    ) in body
    assert "уровень, при достижении или" not in body
    assert "crit-порогом" in body
    assert "нет свежих данных" in body
    assert "warn_max" in body and "crit_max" in body
    assert "warn_min" in body and "crit_min" in body
    assert "motor_hours" in body
    assert "Цветом выделяется только отклонение" in body
    assert "Что посмотреть" in body
    assert "Перейти на дашборд" in body
    assert 'href="/docs"' in body
    assert 'href="/health"' in body


def test_landing_uses_container_width(client, seed_minimal):
    """T-W29: абзацы главной не ограничены узкой колонкой 960px."""
    css = client.get("/static/style.css").text
    assert ".landing p { max-width" not in css
    assert ".landing ul { max-width" not in css



def test_equipment_piston_reference_unbt_950l(client, seed_minimal):
    """T-W30: карточка УНБТ-950L - селектор диаметра поршня и справочные давления."""
    body = client.get("/equipment/1").text
    assert 'id="piston-reference"' in body
    assert 'id="piston-diameter-select"' in body
    assert "Диаметр поршня, мм" in body
    assert "Предельное давление насоса" in body
    assert "Давление настройки КП 50-400" in body
    for diameter in (130, 140, 150, 160, 170, 180, 190):
        assert f'value="{diameter}"' in body
        assert f'data-diameter="{diameter}"' in body
    assert 'value="150" selected' in body
    assert "28 МПа" in body
    assert "30,6 МПа" in body
    assert "17,2" in body and "18,8" in body
    assert "35,7" in body
    assert 'id="piston-data"' in body
    assert (
        "Источник: руководство по эксплуатации УНБТ-950L (данные производителя), "
        "см. docs/SOURCES.md" in body
    )
    assert "docs/equipment" not in body


def test_equipment_piston_reference_unbt_1180l1(client, db_session, seed_minimal):
    """T-W31: карточка УНБТ-1180L1 - справочник из РЭ 06 (диаметры 140-190)."""
    unit = Equipment(
        model="УНБТ-1180L1",
        serial_no="SN-1180",
        install_date=date(2024, 5, 1),
        type="mud_pump",
        role="main",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(unit)
    db_session.commit()
    body = client.get(f"/equipment/{unit.id}").text
    assert 'id="piston-diameter-select"' in body
    for diameter in (140, 150, 160, 170, 180, 190):
        assert f'value="{diameter}"' in body
    assert 'value="150" selected' in body
    assert "32,6 МПа" in body
    assert "34,3 МПа" in body
    assert "21,4" in body and "22,5" in body
    assert "docs/SOURCES.md" in body
    assert "docs/equipment" not in body



def test_equipment_piston_reference_not_applicable(client, db_session, seed_minimal):
    """T-W32: Derrick и ШН-150 - блок диаметра поршня помечен «не применимо»."""
    derrick = client.get("/equipment/2").text
    assert 'id="piston-diameter-select"' not in derrick
    assert "не применимо" in derrick.lower()

    aux = Equipment(
        model="ШН-150",
        serial_no="SN-005",
        install_date=date(2025, 3, 5),
        type="aux_pump",
        role="aux",
        rig_id=1,
        site="БУ Северная-7",
    )
    db_session.add(aux)
    db_session.commit()
    body = client.get(f"/equipment/{aux.id}").text
    assert 'id="piston-diameter-select"' not in body
    assert "не применимо" in body.lower()


def test_og_image_dimensions_and_clean_meta(client, seed_minimal):
    """T-W33: OG-изображение 1200x630; meta-описания без «Нет данных»."""
    for path in ("/", "/dashboard"):
        body = client.get(path).text
        match = re.search(r'<meta property="og:description" content="([^"]*)"', body)
        assert match is not None
        description = match.group(1).lower()
        assert "нет данных" not in description
        assert "нет свежих данных" not in description
        twitter = re.search(r'<meta name="twitter:description" content="([^"]*)"', body)
        assert twitter is not None
        assert "нет данных" not in twitter.group(1).lower()

    image = client.get("/static/og-image.png")
    assert image.status_code == 200
    assert image.content[:8] == b"\x89PNG\r\n\x1a\n"
    width = int.from_bytes(image.content[16:20], "big")
    height = int.from_bytes(image.content[20:24], "big")
    assert (width, height) == (1200, 630)
