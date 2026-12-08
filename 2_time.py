import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from datetime import datetime

# ---------------------------------------------------------
# 1. 페이지 기본 설정 (가장 먼저 호출)
# ---------------------------------------------------------
st.set_page_config(page_title="부산대 공강 핫플", page_icon="🏫", layout="wide")


# ---------------------------------------------------------
# 2. 데이터 전처리 함수 정의
# ---------------------------------------------------------
def clean_place_name(place):
    """
    장소명에서 띄어쓰기를 제거한 뒤,
    '중앙도서관'이 포함되면 '중앙도서관'으로,
    '새벽'이 포함되면 '새벽벌도서관'으로 통일하는 함수입니다.
    """
    no_space = str(place).replace(" ", "")

    if "중앙도서관" in no_space:
        return "중앙도서관"
    elif "새벽" in no_space:
        return "새벽벌도서관"
    elif "넉터" in no_space:
        return "넉넉한터(넉터)"
    else:
        return str(place).strip()


# ---------------------------------------------------------
# 3. 부산대 장전캠퍼스 구역 및 세부 장소별 좌표 딕셔너리
# ---------------------------------------------------------
ZONE_COORDS = {
    "100번대": (35.2312, 129.0825),  # 공학관 일대
    "200번대": (35.2323, 129.0837),  # 자연과학관, 운죽정 일대
    "300번대": (35.2335, 129.0808),  # 인문관, 문창회관 일대
    "400번대": (35.2348, 129.0815),  # 사회관, 성학관, 새벽벌도서관 일대
    "500번대": (35.2358, 129.0801),  # 중앙도서관, 경제통상관 일대
    "600번대": (35.2369, 129.0785),  # 예술관, 조형관 일대
    "700번대": (35.2344, 129.0782),  # 사범관, 학생회관 일대
    "기타(야외/미상)": (35.2318, 129.0842)  # 넉넉한터 일대
}

PLACE_COORDS = {
    "8공학관 라운지": (35.2310, 129.0822),
    "운죽정": (35.2325, 129.0838),
    "인문관 창가 테이블": (35.2336, 129.0802),
    "인문마루": (35.2338, 129.0807),
    "문창회관 카페": (35.2331, 129.0816),
    "새벽벌도서관": (35.2352, 129.0817),
    "성학관 옥상": (35.2347, 129.0805),
    "진리의 뜰": (35.2343, 129.0812),
    "중앙도서관": (35.2357, 129.0803),
    "경통대 여자휴게실 ..": (35.2361, 129.0795),
    "제2사범관 영어교육과 과방": (35.2349, 129.0778),
    "학생회관": (35.2341, 129.0788),
    "넉넉한터(넉터)": (35.2318, 129.0843)
}

# ---------------------------------------------------------
# 4. 페이지 맨 위 제목 및 담당자 표기 (채점 기준)
# ---------------------------------------------------------
st.title("부산대 헌내기가 알려주는 공강시간 핫플레이스!")
st.caption("담당: 이은채(영어영문학과)")
st.write("부산대학교 선배들의 설문 데이터를 바탕으로 정리한 캠퍼스 공강 꿀명소 지도입니다. 건물 구역과 공강 시간을 선택해 나에게 딱 맞는 장소를 찾아보세요!")
st.divider()

# ---------------------------------------------------------
# 5. data/ 폴더에서 CSV 데이터 불러오기 및 전처리
# ---------------------------------------------------------
CSV_PATH = "data/pnu_survey.csv"

# data/pnu_survey.csv 파일 읽기
raw_df = pd.read_csv(CSV_PATH)
df = raw_df.copy()

# 긴 질문 형태의 열 이름을 다루기 쉽게 간단한 이름으로 변경
col_time = "4. 학기 중 수업과 수업 사이의 하루 평균 공강 시간은 어느 정도입니까? "
col_place = "6. 부산대학교 캠퍼스 내에서 공강 시간을 보내기에 가장 좋은 장소 한 곳을 구체적으로 적어주세요."
col_zone = "7. 위 6번 문항에서 응답하신 장소의 건물 번호는 몇 번 대입니까? "
col_reason = "8. 6번 문항에서 선택한 장소를 공강 시간에 주로 이용하는 이유는 무엇입니까? 자유롭게 작성해 주세요.  "

df = df.rename(columns={
    col_time: "공강시간",
    col_place: "장소",
    col_zone: "건물번호",
    col_reason: "추천이유"
})

# 빈 응답(결측치) 제거
df = df.dropna(subset=["장소", "건물번호", "추천이유"])

# 장소명 통일 전처리 함수 적용
df["정리된_장소"] = df["장소"].apply(clean_place_name)

# 건물 번호 정리 ('번대'가 포함되지 않은 야외 공간 응답 통일)
df["건물번호"] = df["건물번호"].apply(
    lambda x: x if "번대" in str(x) else "기타(야외/미상)"
)

# ---------------------------------------------------------
# 6. 핵심 기능: 건물 구역 & 공강 시간별 맞춤형 필터 UI
# ---------------------------------------------------------
filter_col1, filter_col2 = st.columns(2)

with filter_col1:
    zone_options = ["전체 보기", "100번대", "200번대", "300번대", "400번대", "500번대", "600번대", "700번대", "기타(야외/미상)"]
    selected_zone = st.selectbox("🏢 건물 번호 구역을 선택하세요:", zone_options)

with filter_col2:
    time_options = [
        "전체 시간",
        "30분 미만 (거의 없음)",
        "30분 이상 ~ 1시간 미만",
        "1시간 이상 ~ 2시간 미만",
        "2시간 이상 ~ 3시간 미만",
        "3시간 이상"
    ]
    selected_time = st.selectbox("⏰ 내 공강 시간을 선택하세요:", time_options)

# 선택한 조건에 맞게 데이터 필터링
filtered_df = df.copy()

if selected_zone != "전체 보기":
    filtered_df = filtered_df[filtered_df["건물번호"] == selected_zone]

if selected_time != "전체 시간":
    filtered_df = filtered_df[filtered_df["공강시간"] == selected_time]

# ---------------------------------------------------------
# 7. 지도 시각화 (부산대 장전캠퍼스 마커 표시)
# ---------------------------------------------------------
st.subheader(f"🗺️ 추천 장소 지도 ({selected_zone} / {selected_time})")

pnu_center = [35.2338, 129.0815]
m = folium.Map(location=pnu_center, zoom_start=16)

if filtered_df.empty:
    st.info("선택하신 조건에 해당하는 추천 장소가 아직 없습니다. 다른 구역이나 시간을 선택해 보세요!")
else:
    # 동일한 건물번호와 장소끼리 묶어 추천 이유를 리스트로 모음
    grouped = filtered_df.groupby(["건물번호", "정리된_장소"])["추천이유"].apply(list).reset_index()

    for idx, row in grouped.iterrows():
        zone = row["건물번호"]
        place = row["정리된_장소"]
        reasons = row["추천이유"]

        lat, lon = PLACE_COORDS.get(place, ZONE_COORDS.get(zone, pnu_center))
        tooltip_text = f"[{zone}] {place} (추천 {len(reasons)}건)"

        # 팝업 HTML 구성
        reasons_html = ""
        for i, reason in enumerate(reasons, start=1):
            clean_reason = str(reason).replace("\n", "<br>")
            reasons_html += f"<p style='margin: 6px 0;'><b>추천 {i}:</b> {clean_reason}</p>"

        popup_html = f"""
        <div style="width: 260px; font-family: 'Malgun Gothic', sans-serif; line-height: 1.4;">
            <h4 style="margin-bottom: 8px; color: #005BAC;">📍 {place} ({zone})</h4>
            <hr style="margin: 6px 0;">
            {reasons_html}
        </div>
        """

        folium.Marker(
            location=[lat, lon],
            tooltip=tooltip_text,
            popup=folium.Popup(popup_html, max_width=300),
            icon=folium.Icon(color="blue", icon="info-sign")
        ).add_to(m)

st_folium(m, use_container_width=True, height=550, returned_objects=[])

# ---------------------------------------------------------
# 8. 차트 시각화: 선배들의 추천 순위 막대그래프 (초록색)
# ---------------------------------------------------------
st.divider()
st.subheader("📊 선배들의 추천 순위")

if filtered_df.empty:
    st.write("표시할 데이터가 없습니다.")
else:
    st.write(f"선택된 조건에서 총 **{len(filtered_df)}명**의 선배가 추천한 장소 순위입니다.")
    place_counts = filtered_df["정리된_장소"].value_counts()
    st.bar_chart(place_counts, color="#2E8B57")

# ---------------------------------------------------------
# 9. 나만의 공강 꿀명소 제보하기 폼
# ---------------------------------------------------------
st.divider()

# 새로고침 후에도 성공 메시지가 사라지지 않고 보이도록 처리
if "submit_msg" in st.session_state:
    st.success(st.session_state["submit_msg"])
    del st.session_state["submit_msg"]

with st.expander("➕ 나도 공강 꿀명소 제보하기 (클릭해서 열기)"):
    st.write("내가 자주 가는 부산대 공강 명소가 지도에 없나요? 아래 양식을 작성해 등록하면 지도에 바로 반영됩니다!")

    with st.form("add_place_form", clear_on_submit=True):
        form_col1, form_col2, form_col3 = st.columns(3)

        with form_col1:
            new_place = st.text_input("장소명 (예: 새벽벌도서관 2층, 넉터 벤치)")
        with form_col2:
            new_zone = st.selectbox("건물 번호 구역", ["100번대", "200번대", "300번대", "400번대", "500번대", "600번대", "700번대", "건물 번호가 없는 야외 공간이거나 잘 모르겠음"])
        with form_col3:
            new_time = st.selectbox("나의 평균 공강 시간", [
                "30분 미만 (거의 없음)",
                "30분 이상 ~ 1시간 미만",
                "1시간 이상 ~ 2시간 미만",
                "2시간 이상 ~ 3시간 미만",
                "3시간 이상"
            ])

        new_reason = st.text_area("추천 이유를 자유롭게 적어주세요!")
        submitted = st.form_submit_button("지도에 내 명소 등록하기")

        if submitted:
            if not new_place or not new_place.strip() or not new_reason or not new_reason.strip():
                st.warning("장소명과 추천 이유를 모두 입력해 주세요!")
            else:
                new_row = pd.DataFrame([{
                    "타임스탬프": datetime.now().strftime("%Y. %m. %d %H:%M:%S"),
                    "1. 귀하의 성별은 무엇입니까? ": "미입력",
                    "2. 귀하는 현재 몇 학년에 재학 중입니까? ": "미입력",
                    "3. 귀하의 소속 단과대학은 어디입니까? ": "미입력",
                    col_time: new_time,
                    "학교에 머무는 동안 가장 많은 시간을 보내는 건물에 위치해 있습니까? ": new_zone,
                    col_place: new_place.strip(),
                    col_zone: new_zone,
                    col_reason: new_reason.strip()
                }])

                # data/pnu_survey.csv 파일에 새 응답을 합쳐서 저장
                updated_df = pd.concat([raw_df, new_row], ignore_index=True)
                updated_df.to_csv(CSV_PATH, index=False, encoding="utf-8-sig")

                # 새로고침 직후 화면에 띄울 메시지를 저장한 뒤 새로고침 실행
                st.session_state["submit_msg"] = f"'{new_place.strip()}' 장소가 성공적으로 등록되었습니다! 지도가 업데이트되었습니다."
                st.rerun()