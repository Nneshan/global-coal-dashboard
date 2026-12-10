import streamlit as st
import pandas as pd
import plotly.express as px

# Настройки страницы
st.set_page_config(
    page_title="Global Coal Mine Dashboard",
    layout="wide"
)

# Загрузка данных
df = pd.read_csv("coal_mines.csv")

# Заголовок
st.title("Global Coal Mine Dashboard")
st.caption("Интерактивный анализ угольных шахт")

# Подготовка вариантов фильтрации
all_countries = sorted(df["Country"].dropna().unique().tolist())
all_statuses = sorted(df["Status"].dropna().unique().tolist())
all_types = sorted(df["ROM or Saleable"].dropna().unique().tolist())

# Фильтры
st.sidebar.header("Фильтры")

# Начальные значения фильтров
if "country_filter" not in st.session_state:
    st.session_state["country_filter"] = all_countries

if "status_filter" not in st.session_state:
    st.session_state["status_filter"] = all_statuses

if "type_filter" not in st.session_state:
    st.session_state["type_filter"] = all_types


# Функци сброса фильтров
def reset_filters():
    st.session_state["country_filter"] = all_countries
    st.session_state["status_filter"] = all_statuses
    st.session_state["type_filter"] = all_types


# Кнопка сброса
st.sidebar.button(
    "Сбросить фильтры",
    on_click=reset_filters
)


# Выбор фильтров
selected_countries = st.sidebar.multiselect(
    "Страна",
    options=all_countries,
    key="country_filter"
)

selected_statuses = st.sidebar.multiselect(
    "Статус шахты",
    options=all_statuses,
    key="status_filter"
)

selected_types = st.sidebar.multiselect(
    "Тип учёта добычи",
    options=all_types,
    key="type_filter"
)
# Выбор года добычи
selected_year = st.sidebar.selectbox(
    "Год добычи",
    options=list(range(2023, 2016, -1)),
    index=0
)


# Применение фильтров
filtered_df = df[
    df["Country"].isin(selected_countries)
    & df["Status"].isin(selected_statuses)
    & df["ROM or Saleable"].isin(selected_types)
]

# Основные показатели
production_column = f"Coal Output (Annual, Mt) {selected_year}"

year_df = filtered_df[filtered_df[production_column].notna()]

total_mines = len(year_df)
total_countries = year_df["Country"].nunique()
avg_capacity = year_df["Capacity (Mtpa)"].mean()
total_production = year_df[production_column].sum(min_count=1)

col1, col2, col3, col4 = st.columns(4)

col1.metric("Количество шахт", f"{total_mines:,}")
col2.metric("Количество стран", total_countries)
col3.metric(
    "Средняя мощность (Mtpa)",
    f"{avg_capacity:.2f}" if pd.notna(avg_capacity) else "—"
)
col4.metric(f"Добыча за {selected_year} год (Mt)", f"{total_production:,.2f}" if pd.notna(total_production) else "—")

# Количество шахт по странам
st.subheader("Распределение шахт по странам")

production_column = f"Coal Output (Annual, Mt) {selected_year}"

country_counts = (
    filtered_df[filtered_df[production_column].notna()]
    ["Country"]
    .value_counts()
    .head(10)
    .reset_index()
)

country_counts.columns = ["Страна", "Количество шахт"]

if not country_counts.empty:
    fig = px.bar(
        country_counts,
        x="Количество шахт",
        y="Страна",
        orientation="h",
        title=f"Топ-10 стран по количеству шахт в {selected_year} году"
    )

    fig.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Нет данных для выбранного года и фильтров.")

# Суммарная добыча по странам
st.subheader("Добыча угля по странам")

production_column = f"Coal Output (Annual, Mt) {selected_year}"

country_production = (
    filtered_df.groupby("Country")[production_column]
    .sum(min_count=1)
    .dropna()
    .sort_values(ascending=False)
    .head(10)
    .reset_index()
)

country_production.columns = ["Страна", "Добыча (Mt)"]

if not country_production.empty:
    fig_production = px.bar(
        country_production,
        x="Добыча (Mt)",
        y="Страна",
        orientation="h",
        title=f"Топ-10 стран по объёму добычи угля в {selected_year} году",
        labels={"Добыча (Mt)": "Добыча, млн тонн"}
    )

    fig_production.update_layout(
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(fig_production, use_container_width=True)
else:
    st.info("Нет данных о добыче для выбранного года и фильтров.")

# Динамика добычи по годам
st.subheader("Динамика добычи угля")

years = range(2017, 2024)

production_trend = pd.DataFrame({
    "Год": years,
    "Количество шахт": [
        filtered_df[f"Coal Output (Annual, Mt) {year}"].count()
        for year in years
    ],
    "Средняя добыча (Mt)": [
        filtered_df[f"Coal Output (Annual, Mt) {year}"].mean()
        for year in years
    ],
    "Медианная добыча (Mt)": [
        filtered_df[f"Coal Output (Annual, Mt) {year}"].median()
        for year in years
    ]
})

if production_trend["Количество шахт"].sum() > 0:

    fig_trend = px.line(
        production_trend,
        x="Год",
        y=["Средняя добыча (Mt)", "Медианная добыча (Mt)"],
        markers=True,
        hover_data=["Количество шахт"],
        title="Средняя и медианная добыча по годам"
    )

    fig_trend.update_layout(
        xaxis_title="Год",
        yaxis_title="Добыча на одну шахту (Mt)",
        legend_title="Показатель"
    )

    st.plotly_chart(fig_trend, width="stretch")

else:
    st.info("Нет данных о добыче для выбранных фильтров.")

# Распределение шахт по мощности
st.subheader("Распределение шахт по мощности")

capacity_df = filtered_df.dropna(subset=["Capacity (Mtpa)"]).copy()

capacity_df["Категория мощности"] = pd.cut(
    capacity_df["Capacity (Mtpa)"],
    bins=[0, 1, 5, 10, float("inf")],
    labels=["До 1 Mtpa", "1–5 Mtpa", "5–10 Mtpa", "Более 10 Mtpa"],
    include_lowest=True
)

capacity_counts = (
    capacity_df["Категория мощности"]
    .value_counts(sort=False)
    .reset_index()
)

capacity_counts.columns = ["Категория мощности", "Количество шахт"]

if not capacity_counts.empty:
    fig_capacity = px.bar(
        capacity_counts,
        x="Категория мощности",
        y="Количество шахт",
        title="Распределение шахт по годовой мощности"
    )

    st.plotly_chart(fig_capacity, use_container_width=True)
else:
    st.info("Нет данных о мощности для выбранных фильтров.")

# Таблица шахт
st.subheader("Данные о шахтах")

table_columns = [
    "Country",
    "Mine Name",
    "Status",
    "ROM or Saleable",
    "Capacity (Mtpa)",
    "Coal Output (Annual, Mt) 2023"
]

st.dataframe(
    filtered_df[table_columns],
    use_container_width=True,
    hide_index=True
)
# Экспорт данных
st.subheader("Экспорт данных")

csv_data = filtered_df.to_csv(
    index=False,
    sep=";",
    encoding="utf-8-sig"
)

st.download_button(
    label="Скачать CSV",
    data=csv_data,
    file_name="coal_mines_filtered.csv",
    mime="text/csv"
)
