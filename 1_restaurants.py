"""부산대 맛집 지도 (작성자: 김가현, 행정학과, 202605105)."""

from pathlib import Path
import re
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium


# 필요한 열 목록 상수 정의
REQUIRED_COLUMNS = [
    "가게명",
    "메뉴",
    "가격대",
    "고객 평점",
    "도로명 주소",
    "위도",
    "경도",
]

# 무료 지도 타일 URL 및 출처 상수
ESRI_WORLD_STREET_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "World_Street_Map/MapServer/tile/{z}/{y}/{x}"
)
ESRI_ATTR = "Tiles &copy; Esri"

OSM_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
OSM_ATTR = "&copy; OpenStreetMap contributors"


def get_data_file_path() -> Path:
    """현재 파일 위치 기준으로 상위 폴더 아래 data/restaurants.csv 경로를 반환합니다."""
    current_file = Path(__file__).resolve()
    project_root = current_file.parent.parent
    return project_root / "data" / "restaurants.csv"


def parse_price_range(price_text: object) -> tuple[int | None, int | None]:
    """가격대 문자열에서 최소 금액과 최대 금액(정수, 원 단위)을 추출합니다."""
    if pd.isna(price_text):
        return None, None

    # 쉼표가 포함된 숫자 패턴(예: 12,000)을 모두 찾아 정수로 변환
    raw_numbers = re.findall(r"\d[\d,]*", str(price_text))
    if not raw_numbers:
        return None, None

    prices = [int(num.replace(",", "")) for num in raw_numbers]
    return min(prices), max(prices)


@st.cache_data(show_spinner="부산대 맛집 데이터를 불러오는 중...")
def load_restaurant_data(csv_path_str: str) -> pd.DataFrame:
    """필요한 열만 선택해 CSV를 한 번만 읽고 전처리한 데이터프레임을 반환합니다."""
    df = pd.read_csv(
        csv_path_str,
        encoding="utf-8-sig",
        usecols=REQUIRED_COLUMNS,
    )

    # 위도·경도·평점을 숫자형으로 변환하고 좌표 결측치 제거
    df["위도"] = pd.to_numeric(df["위도"], errors="coerce")
    df["경도"] = pd.to_numeric(df["경도"], errors="coerce")
    df["고객 평점"] = pd.to_numeric(df["고객 평점"], errors="coerce")
    df = df.dropna(subset=["위도", "경도"]).copy()

    # 가격대 슬라이더 필터링을 위한 최소/최대 가격 열 추가
    parsed_prices = df["가격대"].apply(parse_price_range)
    df["최소가격"] = [item[0] for item in parsed_prices]
    df["최대가격"] = [item[1] for item in parsed_prices]

    return df


def filter_restaurants(
    df: pd.DataFrame,
    selected_menu: str,
    price_range: tuple[int, int],
    min_rating: float,
) -> pd.DataFrame:
    """선택한 메뉴, 가격대 범위, 최소 고객 평점 조건으로 맛집을 필터링합니다."""
    filtered = df.copy()

    # 메뉴 필터 ('전체'가 아닐 때만 일치하는 메뉴 선택)
    if selected_menu != "전체":
        filtered = filtered[filtered["메뉴"] == selected_menu]

    # 가격대 필터: 슬라이더 구간 [min_sel, max_sel]과 가게 가격대 [최소가격, 최대가격]이 겹치면 포함
    min_sel, max_sel = price_range
    valid_price = filtered["최소가격"].notna() & filtered["최대가격"].notna()
    price_overlap = (filtered["최소가격"] <= max_sel) & (filtered["최대가격"] >= min_sel)
    filtered = filtered[valid_price & price_overlap]

    # 평점 필터: 선택한 별점(0.0 ~ 5.0) 이상인 가게만 선택
    filtered = filtered[filtered["고객 평점"] >= min_rating]

    return filtered.reset_index(drop=True)


def build_restaurant_map(df: pd.DataFrame) -> folium.Map:
    """필터링된 맛집 위치를 Folium 지도로 생성하고 타일 레이어를 추가합니다."""
    # 데이터가 있으면 평균 좌표, 없으면 부산대 인근 기본 좌표 사용
    if len(df) > 0:
        center_lat = float(df["위도"].mean())
        center_lon = float(df["경도"].mean())
    else:
        center_lat = 35.2320
        center_lon = 129.0845

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=16,
        tiles=None,
    )

    # 1) Esri.WorldStreetMap 타일 추가 (show=False로 두어 빈 타일 발생 시에도 화면이 회색으로 멈추지 않게 함)
    folium.TileLayer(
        tiles=ESRI_WORLD_STREET_URL,
        attr=ESRI_ATTR,
        name="Esri.WorldStreetMap",
        overlay=False,
        control=True,
        show=False,
    ).add_to(m)

    # 2) 무료 OpenStreetMap 타일 추가 (기본 표시)
    folium.TileLayer(
        tiles=OSM_URL,
        attr=OSM_ATTR,
        name="OpenStreetMap",
        overlay=False,
        control=True,
        show=True,
    ).add_to(m)

    # 우측 상단 레이어 전환 컨트롤 추가
    folium.LayerControl(position="topright").add_to(m)

    # 각 맛집 위치에 마커 및 팝업/툴팁 추가
    for _, row in df.iterrows():
        name = str(row["가게명"])
        menu = str(row["메뉴"])
        price = str(row["가격대"])
        rating = row["고객 평점"]
        address = str(row["도로명 주소"])
        rating_text = f"{rating:.2f} / 5.0" if pd.notna(rating) else "평점 정보 없음"

        popup_html = (
            f"<div style='min-width: 190px; font-size: 13px;'>"
            f"<b>{name}</b> ({menu})<br>"
            f"평점: {rating_text}<br>"
            f"가격대: {price}<br>"
            f"주소: {address}"
            f"</div>"
        )

        folium.Marker(
            location=[float(row["위도"]), float(row["경도"])],
            popup=folium.Popup(popup_html, max_width=280),
            tooltip=f"{name} ({rating_text})",
            icon=folium.Icon(color="red", icon="cutlery", prefix="fa"),
        ).add_to(m)

    return m


def render_filter_controls(df: pd.DataFrame) -> tuple[str, tuple[int, int], float]:
    """메뉴 선택박스, 0~50,000원 가격대 슬라이더, 별점(0~5점) 슬라이더를 렌더링합니다."""
    st.subheader("검색 조건 설정")

    col1, col2, col3 = st.columns([1.2, 1.4, 1.4])

    # 1) 메뉴 selectbox
    menu_options = ["전체"] + sorted(df["메뉴"].dropna().unique().tolist())
    with col1:
        selected_menu = st.selectbox(
            "메뉴 선택",
            options=menu_options,
            index=0,
            help="원하는 메뉴를 고르거나 '전체'를 선택하세요.",
        )

    # 2) 0원 ~ 50,000원 가격대 슬라이더
    with col2:
        price_range = st.slider(
            "가격대 범위 (원)",
            min_value=0,
            max_value=50_000,
            value=(0, 50_000),
            step=1_000,
            format="%d원",
        )

    # 3) 평점 기준 별 다섯 개(0~5점, 0.5점 단위) 슬라이더
    with col3:
        min_rating = st.slider(
            "최소 고객 평점 (최대 ★5개)",
            min_value=0.0,
            max_value=5.0,
            value=0.0,
            step=0.5,
            format="%.1f점",
        )
        star_count = int(round(min_rating))
        stars_visual = "★" * star_count + "☆" * (5 - star_count)
        st.caption(f"선택한 평점 기준: {stars_visual} ({min_rating:.1f}점 이상)")

    return selected_menu, price_range, min_rating


def render_results_and_download(filtered_df: pd.DataFrame) -> None:
    """필터링된 맛집 목록 표와 CSV 다운로드 버튼을 출력합니다."""
    st.subheader("필터링된 맛집 목록")

    display_columns = ["가게명", "메뉴", "가격대", "고객 평점", "도로명 주소"]
    table_df = filtered_df[display_columns].copy()

    st.dataframe(
        table_df,
        use_container_width=True,
        hide_index=True,
    )

    # utf-8-sig 인코딩으로 Excel에서도 한글이 깨지지 않는 CSV 다운로드 제공
    csv_bytes = table_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button(
        label="필터링 결과 CSV 다운로드",
        data=csv_bytes,
        file_name="busan_univ_filtered_restaurants.csv",
        mime="text/csv",
    )


def main() -> None:
    """페이지 전체 실행 흐름을 제어하는 메인 함수입니다."""
    st.set_page_config(
        page_title="부산대 맛집 지도 분석",
        page_icon="🗺️",
        layout="wide",
    )

    st.title("부산대 맛집 지도 및 조건별 필터링")
    st.caption("작성자: 김가현 (행정학과, 202605105) | 데이터 출처: 부산대 맛집 정보 CSV")

    csv_path = get_data_file_path()
    if not csv_path.exists():
        st.error(f"데이터 파일을 찾을 수 없습니다: {csv_path}")
        st.stop()

    # 캐시된 데이터 로드 (앱 실행 중 1회만 파일 읽기 수행)
    raw_df = load_restaurant_data(str(csv_path))

    # ① 전체 가게 기준 요약 지표 표시
    m1, m2, m3 = st.columns(3)
    m1.metric("전체 등록 맛집 수", f"{len(raw_df)}곳")
    m2.metric("메뉴 카테고리 수", f"{raw_df['메뉴'].nunique()}종")
    m3.metric("전체 평균 평점", f"{raw_df['고객 평점'].mean():.2f}점")

    st.divider()

    # ② 사용자 입력 위젯 렌더링
    selected_menu, price_range, min_rating = render_filter_controls(raw_df)

    # 조건에 따른 데이터 필터링
    filtered_df = filter_restaurants(raw_df, selected_menu, price_range, min_rating)

    st.info(
        f"현재 조건에 맞는 맛집: **{len(filtered_df)}곳** "
        f"(메뉴: `{selected_menu}` | 가격대: `{price_range[0]:,}원 ~ {price_range[1]:,}원` | "
        f"평점: `{min_rating:.1f}점 이상`)"
    )

    # ③ Folium 지도 표시
    st.subheader("맛집 위치 지도")
    if len(filtered_df) == 0:
        st.warning("선택한 조건에 해당하는 맛집이 없습니다. 가격대나 평점 조건을 넓혀보세요.")
    else:
        restaurant_map = build_restaurant_map(filtered_df)
        st_folium(
            restaurant_map,
            width=None,
            height=500,
            returned_objects=[],
        )

    st.divider()

    # ④ 맛집 목록 표 및 결과 CSV 다운로드
    render_results_and_download(filtered_df)


if __name__ == "__main__":
    main()