# =============================================================
#  [메인 페이지]  담당: 팀장
#  실행 방법:  streamlit run app.py
#
#  팀장은 아래 "✏️ 여기만 바꾸세요" 부분의 글자만 바꾸면 됩니다.
#  팀원 페이지를 합칠 때는 4) 페이지 목록에 한 줄씩 추가하세요.
#  코드는 고치지 않아도 됩니다.
# =============================================================
from pathlib import Path

import streamlit as st

# ✏️ 여기만 바꾸세요 ------------------------------------------

# 1) 앱 이름과 한 줄 소개
PROJECT_TITLE = "🐥새내기를 위한 부산대 지침서 📖"
ONE_LINE = "✌️ 27학번 새내기들을 위해 26학번 헌내기들이 뭉쳤다!! \n\n 📢 부산대 새내기들 주목! 부산대 맛집을 찾고, 공강 핫플도 알고, 퀴즈를 통해 꿀팁도 얻어가는 앱입니다."

# 2) 목표 한 문장 (누가 / 무엇을 하려고 / 이 앱을 쓰나요?)
GOAL = "부산대학교 신입생들이 대학생활에 필요한 정보와 노하우를 얻어 낯선 캠퍼스에 빠르게 적응하기 위해 이 앱을 사용합니다."

# 3) 팀원 소개: (역할, 이름, 학과, 담당 페이지)
TEAM = [
    ("팀장", "김시현", "지리교육과", "🏠 메인 페이지"),
    ("팀원", "김가현", "행정학과", "🍜 부산대 맛집 지도"),
    ("팀원", "이은채", "영어영문학과", "☕️ 부산대 공강 핫플 추천"),
    ("팀원", "이다은", "노어노문학과", "🏆 부산대 퀴즈 : 새내기를 위한 생활 꿀팁"),
]

# 4) 페이지 목록: (파일 경로, 아이콘, 메뉴에 보일 이름, 이 페이지에서 할 수 있는 것)
#    팀원 페이지를 pages 폴더에 넣고 여기에 한 줄씩 추가하세요.
#    여기 적은 순서대로 왼쪽 메뉴에 나옵니다.
PAGES = [
    ("pages/1_restaurants.py", "🍜", "부산대 맛집 지도", "선배와의 밥약이나 점심식사를 어디서 해야 할지 고민된다면? 이 지도를 통해 식당의 평점과 가격대 위치까지 알아보세요."),
    ("pages/2_time.py", "☕️", "부산대 공강 핫플 추천", "공강시간 어디서 보낼지 고민된다면? 선배들의 공강 핫플을 추천받고, 나의 핫플도 등록해보세요."),
    ("pages/3_quiz_page.py", "🏆", "부산대 퀴즈", "아직 부산대에 대해 모르는게 많다면? 이 퀴즈를 통해 헌내기 선배들의 생생한 꿀팁들을 얻어가세요."),
]

# 5) 데이터 출처 (데이터 이름과 어디서 받았는지)
DATA_SOURCES = [
    "부산대학교 식당 정보 · 공공데이터포털 부산대 맛집 정보  (2026년 11월 내려받음) ",
    "부산대 식당 평점 및 위치 · 네이버 지도와 카카오맵 (2026년 11월 내려받음)",
    "부산대 공강 핫플 · 구글 폼즈 (2026년 11월 직접 제작) ",
]

# ------------------------------------------------------------


def show_header():
    st.title(PROJECT_TITLE)
    st.write(ONE_LINE)
    st.info(f"🎯 **목표**  \n{GOAL}")


def show_team():
    st.subheader("👥 팀원 소개")
    rows = [
        {"역할": role, "이름": name, "학과": major, "담당": page}
        for role, name, major, page in TEAM
    ]
    st.dataframe(rows, hide_index=True)


def show_pages():
    st.subheader("🗂️ 페이지 안내")
    st.caption("왼쪽 메뉴에서 페이지를 고르세요.")
    for _, icon, name, desc in PAGES:
        st.markdown(f"- {icon} **{name}**: {desc}")


def show_sources():
    st.subheader("📚 데이터 출처")
    for src in DATA_SOURCES:
        st.markdown(f"- {src}")


def home():
    show_header()
    show_team()
    show_pages()
    show_sources()


# ---------------- 여기부터는 바꾸지 마세요 ----------------
# 왼쪽 메뉴를 만들고, 고른 페이지를 보여 줍니다.
def main():
    st.set_page_config(page_title=PROJECT_TITLE, page_icon="🏠", layout="wide")
    here = Path(__file__).resolve().parent
    menu = [st.Page(home, title="메인", icon="🏠", default=True)]
    for path, icon, name, _ in PAGES:
        if (here / path).exists():
            menu.append(st.Page(path, title=name, icon=icon))
        else:
            st.sidebar.warning(f"파일이 없어요: {path}")
    st.navigation(menu).run()


main()




