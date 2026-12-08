
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ==================================================
# 0. 페이지 기본 설정
# ==================================================
st.set_page_config(
    page_title="식중독 기상 데이터 분석",
    page_icon="🌤️",
    layout="wide"
)


# ==================================================
# 1. 데이터 불러오기
# ==================================================
@st.cache_data
def load_data():
    # CSV 파일 불러오기
    try:
        data = pd.read_csv("merged.csv", encoding="utf-8-sig")
    except UnicodeDecodeError:
        data = pd.read_csv("merged.csv", encoding="cp949")

    # 숫자형 데이터로 변환
    data["수치"] = pd.to_numeric(data["수치"], errors="coerce")
    data["평균기온(℃)"] = pd.to_numeric(
        data["평균기온(℃)"], errors="coerce"
    )
    data["강수량(mm)"] = pd.to_numeric(
        data["강수량(mm)"], errors="coerce"
    )

    return data


df = load_data()


# ==================================================
# 2. 데이터 필터링 함수
# ==================================================
def filter_data(df, years=None, regions=None, months=None,
                weather_match=None):

    result = df.copy()

    # 연도 필터링
    if years is not None:
        if not isinstance(years, (list, tuple, set)):
            years = [years]
        result = result[result["연도"].isin(years)]

    # 시군구 필터링
    if regions is not None:
        if not isinstance(regions, (list, tuple, set)):
            regions = [regions]
        result = result[result["시군구"].isin(regions)]

    # 월 필터링
    if months is not None:
        if not isinstance(months, (list, tuple, set)):
            months = [months]

        month_values = [
            int(str(m).replace("월", "").strip()) for m in months
        ]

        data_months = pd.to_numeric(
            result["월별(1)"].astype(str).str.replace(
                "월", "", regex=False
            ),
            errors="coerce"
        )

        result = result[data_months.isin(month_values)]

    # 기상자료 매칭 여부 필터링
    if weather_match is not None:
        if not isinstance(weather_match, (list, tuple, set)):
            weather_match = [weather_match]

        result = result[
            result["기상자료_매칭여부"].isin(weather_match)
        ]

    return result


# ==================================================
# 3. 핵심 지표 KPI 함수
# ==================================================
def kpi(df):

    if df.empty:
        return {
            "총 식중독 발생 건수": 0,
            "평균 기온": None,
            "평균 강수량": None
        }

    return {
        "총 식중독 발생 건수": df["수치"].sum(),
        "평균 기온": df["평균기온(℃)"].mean(),
        "평균 강수량": df["강수량(mm)"].mean()
    }


# ==================================================
# 4. 차트 함수 1
# 기온과 강수량 조건별 평균 식중독 발생 건수
# ==================================================
def chart1(df):

    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="데이터 없음")
        return fig

    data = df.copy()

    # 기온과 강수량의 중앙값 계산
    temp_median = data["평균기온(℃)"].median()
    rain_median = data["강수량(mm)"].median()

    # 기온과 강수량이 모두 중앙값보다 높은지 확인
    data["기상 조건"] = (
        (data["평균기온(℃)"] > temp_median) &
        (data["강수량(mm)"] > rain_median)
    ).map({
        True: "기온·강수량 모두 높은 조건",
        False: "그 외 조건"
    })

    # 조건별 평균 발생 건수 계산
    summary = data.groupby("기상 조건")["수치"].mean().reset_index()

    fig = px.bar(
        summary,
        x="기상 조건",
        y="수치",
        text="수치",
        title="기상 조건별 평균 식중독 발생 건수",
        labels={
            "기상 조건": "기상 조건",
            "수치": "평균 식중독 발생 건수"
        }
    )

    fig.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside"
    )

    return fig


# ==================================================
# 5. 차트 함수 2
# 월별 식중독 발생 건수와 기상 변화
# ==================================================
def chart2(df):

    if df.empty:
        fig = go.Figure()
        fig.update_layout(title="데이터 없음")
        return fig

    data = df.copy()

    # 월 데이터를 숫자로 변환
    data["월"] = pd.to_numeric(
        data["월별(1)"].astype(str).str.replace(
            "월", "", regex=False
        ),
        errors="coerce"
    )

    # 월별 데이터 집계
    monthly = data.groupby("월").agg({
        "수치": "sum",
        "평균기온(℃)": "mean",
        "강수량(mm)": "mean"
    }).reset_index().sort_values("월")

    # 이중 Y축 그래프 생성
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    # 식중독 발생 건수 막대그래프
    fig.add_trace(
        go.Bar(
            x=monthly["월"],
            y=monthly["수치"],
            name="식중독 발생 건수"
        ),
        secondary_y=False
    )

    # 평균 기온 선그래프
    fig.add_trace(
        go.Scatter(
            x=monthly["월"],
            y=monthly["평균기온(℃)"],
            name="평균 기온",
            mode="lines+markers"
        ),
        secondary_y=True
    )

    # 평균 강수량 선그래프
    fig.add_trace(
        go.Scatter(
            x=monthly["월"],
            y=monthly["강수량(mm)"],
            name="평균 강수량",
            mode="lines+markers"
        ),
        secondary_y=True
    )

    fig.update_layout(
        title="월별 식중독 발생 건수와 기상 변화 비교",
        xaxis_title="월",
        legend_title="항목"
    )

    fig.update_yaxes(
        title_text="식중독 발생 건수",
        secondary_y=False
    )

    fig.update_yaxes(
        title_text="기온(℃) / 강수량(mm)",
        secondary_y=True
    )

    return fig


# ==================================================
# 6. 대시보드 제목
# ==================================================
st.title("🌤️ 우리 팀 질문")
st.header("햇빛이 강하고 더운 날씨에 식중독이 가장 많이 발생할까?")
st.write("기상 조건과 식중독 발생 건수의 관계를 데이터로 분석합니다.")

st.divider()


# ==================================================
# 7. 사이드바 필터
# ==================================================
st.sidebar.header("데이터 필터")

# 연도 선택
year_options = sorted(df["연도"].dropna().unique().tolist())
selected_years = st.sidebar.multiselect(
    "연도 선택",
    options=year_options,
    default=year_options
)

# 시군구 선택
region_options = sorted(df["시군구"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect(
    "시군구 선택",
    options=region_options,
    default=region_options
)

# 월 선택
month_data = pd.to_numeric(
    df["월별(1)"].astype(str).str.replace("월", "", regex=False),
    errors="coerce"
).dropna()

month_options = sorted(month_data.astype(int).unique().tolist())

selected_months = st.sidebar.multiselect(
    "월 선택",
    options=month_options,
    default=month_options,
    format_func=lambda x: f"{x}월"
)

# 기상자료 매칭 여부 선택
weather_options = sorted(
    df["기상자료_매칭여부"].dropna().unique().tolist()
)

selected_weather = st.sidebar.multiselect(
    "기상자료 매칭 여부",
    options=weather_options,
    default=weather_options
)


# ==================================================
# 8. 필터링 결과 확인
# ==================================================
filtered_df = filter_data(
    df,
    years=selected_years,
    regions=selected_regions,
    months=selected_months,
    weather_match=selected_weather
)

# 필터 결과가 없으면 경고 표시 후 중단
if filtered_df.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
    st.stop()


# ==================================================
# 9. KPI 카드 3개
# ==================================================
st.subheader("📊 핵심 분석 지표")

result = kpi(filtered_df)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "총 식중독 발생 건수",
        f"{result['총 식중독 발생 건수']:,.0f}건"
    )

with col2:
    temp = result["평균 기온"]
    st.metric(
        "평균 기온",
        f"{temp:.2f}℃" if pd.notna(temp) else "-"
    )

with col3:
    rain = result["평균 강수량"]
    st.metric(
        "평균 강수량",
        f"{rain:.2f}mm" if pd.notna(rain) else "-"
    )


st.divider()


# ==================================================
# 10. 차트 2개 출력
# ==================================================
st.subheader("📈 데이터 분석 차트")

# 차트 1
st.markdown("#### 차트 ① 기상 조건별 식중독 발생 건수")
fig1 = chart1(filtered_df)
st.plotly_chart(fig1, use_container_width=True)

# 차트 2
st.markdown("#### 차트 ② 월별 식중독 발생 건수와 기상 변화")
fig2 = chart2(filtered_df)
st.plotly_chart(fig2, use_container_width=True)


st.divider()


# ==================================================
# 11. 원본 데이터 보기 (접기)
# ==================================================
with st.expander("📋 필터링된 데이터 보기"):
    st.write(f"현재 데이터: {len(filtered_df)}행")
    st.dataframe(filtered_df, use_container_width=True)
