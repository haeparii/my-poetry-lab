import streamlit as st
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
import urllib.parse
from kiwipiepy import Kiwi
import random
import pandas as pd
import wikipedia
import warnings

# [설정] 초기화
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
wikipedia.set_lang("ko")
st.set_page_config(page_title="시적 빅데이터 & 프랙탈 연구실", layout="wide")

# [세션 상태 초기화]
if 'nouns' not in st.session_state: st.session_state.nouns = []
if 'adjs' not in st.session_state: st.session_state.adjs = []
if 'verbs' not in st.session_state: st.session_state.verbs = []
if 'raw_data' not in st.session_state: st.session_state.raw_data = []

# --------------------------------------------------------------------------
# [엔진 1] 구글 뉴스 수집기 (데이터 양 조절 가능)
# --------------------------------------------------------------------------
def harvest_news(query, limit):
    encoded_query = urllib.parse.quote(query)
    url = f"https://news.google.com/rss/search?q={encoded_query}&hl=ko&gl=KR&ceid=KR:ko"
    texts = []
    try:
        response = requests.get(url)
        soup = BeautifulSoup(response.text, 'html.parser')
        items = soup.find_all('item')
        for item in items:
            t = item.find('title').get_text()
            if "-" in t: t = t.rsplit("-", 1)[0].strip()
            texts.append(t)
            if len(texts) >= limit: break
    except: pass
    return texts

# --------------------------------------------------------------------------
# [엔진 2] 위키백과 수집기
# --------------------------------------------------------------------------
def harvest_wiki(query, limit):
    texts = []
    try:
        # 검색 결과 개수도 limit에 맞춰 유동적으로 조절
        search_limit = max(3, int(limit / 5)) 
        for title in wikipedia.search(query, results=search_limit):
            try:
                summary = wikipedia.summary(title, sentences=2)
                texts.append(f"[{title}] {summary}")
            except: continue
            if len(texts) >= limit: break
    except: pass
    return texts

# --------------------------------------------------------------------------
# [엔진 3] 분석기 (진행바 포함)
# --------------------------------------------------------------------------
def analyze_text(text_list):
    kiwi = Kiwi()
    nouns, adjs, verbs = set(), set(), set()
    
    # [복구됨] 진행바 표시
    progress_text = "언어의 지층을 분석 중입니다..."
    my_bar = st.progress(0, text=progress_text)
    total = len(text_list)
    
    for i, text in enumerate(text_list):
        for token in kiwi.tokenize(text):
            if token.tag in ['NNG', 'NNP'] and len(token.form) > 1:
                nouns.add(token.form)
            elif token.tag == 'VA':
                adjs.add(token.form + "다")
            elif token.tag == 'VV':
                verbs.add(token.form + "다")
        
        # 진행률 업데이트
        if total > 0:
            my_bar.progress(min((i + 1) / total, 1.0))
            
    my_bar.empty() # 완료 후 제거
    return list(nouns), list(adjs), list(verbs)

# --------------------------------------------------------------------------
# [엔진 4] 프랙탈 구조 생성기 (복잡도 구현)
# --------------------------------------------------------------------------
def get_recursive_adj(adjs, depth=1):
    if not adjs: return "어떤"
    selected = [random.choice(adjs).replace("다", "") for _ in range(random.randint(1, depth))]
    if len(selected) == 1: return selected[0] + "ㄴ"
    return ", ".join([w + "고" for w in selected[:-1]]) + " " + selected[-1] + "ㄴ"

def get_fractal_noun(nouns, depth=1):
    if not nouns: return "그것"
    return "의 ".join([random.choice(nouns) for _ in range(random.randint(1, depth))])

# --------------------------------------------------------------------------
# [UI] 사이드바 (설정 패널)
# --------------------------------------------------------------------------
with st.sidebar:
    st.header("🗄️ 통합 연구실 제어판")
    keyword_input = st.text_input("씨앗 키워드", placeholder="예: 소멸")
    
    st.markdown("### 1. 소스 설정")
    col1, col2 = st.columns(2)
    with col1: use_news = st.checkbox("뉴스", value=True)
    with col2: use_wiki = st.checkbox("위키백과", value=True)
    
    st.markdown("### 2. 양적 팽창 (Volume)")
    # [복구됨] 데이터 양 조절 슬라이더
    limit_count = st.slider("소스당 수집 문장 수", 10, 100, 50)
    
    if st.button("데이터 채굴 시작", type="primary"):
        if keyword_input:
            all_texts = []
            with st.spinner("빅데이터 수집 및 프랙탈 분석 중..."):
                # 슬라이더 값(limit_count)을 함수에 전달
                if use_news: all_texts.extend(harvest_news(keyword_input, limit_count))
                if use_wiki: all_texts.extend(harvest_wiki(keyword_input, limit_count))
                
                if not all_texts:
                    st.error("데이터를 찾을 수 없습니다.")
                else:
                    n, a, v = analyze_text(all_texts)
                    st.session_state.nouns = n
                    st.session_state.adjs = a
                    st.session_state.verbs = v
                    st.session_state.raw_data = all_texts
                    st.session_state.search_keyword = keyword_input
                    st.success(f"분석 완료: 총 {len(n)+len(a)+len(v)}개의 어휘 추출")
        else:
            st.warning("키워드를 입력하세요.")

    st.markdown("---")
    st.caption(f"현재 보관된 어휘: {len(st.session_state.nouns) + len(st.session_state.adjs) + len(st.session_state.verbs)}개")

# --------------------------------------------------------------------------
# [UI] 메인 화면
# --------------------------------------------------------------------------
st.title("🏛️ 시적 빅데이터 & 프랙탈 연구실")

# 탭 구성: 데이터 관측 / 원본 텍스트(복구됨) / 프랙탈 건축
tab1, tab2, tab3 = st.tabs(["📊 데이터 관측", "📜 원본 텍스트", "🌌 프랙탈 문장 건축"])

with tab1:
    if st.session_state.nouns:
        max_len = max(len(st.session_state.nouns), len(st.session_state.adjs), len(st.session_state.verbs))
        n_list = st.session_state.nouns + [""] * (max_len - len(st.session_state.nouns))
        a_list = st.session_state.adjs + [""] * (max_len - len(st.session_state.adjs))
        v_list = st.session_state.verbs + [""] * (max_len - len(st.session_state.verbs))
        
        st.dataframe(pd.DataFrame({"명사": n_list, "형용사": a_list, "동사": v_list}), 
                     use_container_width=True, height=500)
    else:
        st.info("왼쪽 사이드바에서 데이터 채굴을 먼저 진행해주세요.")

with tab2:
    st.subheader("수집된 날것의 언어들 (Raw Data)")
    if st.session_state.raw_data:
        st.text_area("수집된 텍스트 목록", value="\n".join(st.session_state.raw_data), height=400)
    else:
        st.info("수집된 데이터가 없습니다.")

with tab3:
    st.subheader("구조적 증폭 (Structural Amplification)")
    
    if st.session_state.nouns:
        col1, col2 = st.columns([3, 1])
        with col1:
            # 프랙탈 심도 조절 슬라이더
            complexity = st.slider("문장의 복잡도 (프랙탈 심도)", 1, 5, 2)
            st.caption("높을수록 'A의 B의 C'와 같이 명사의 연결 고리가 깊어집니다.")
        with col2:
            st.write("")
            btn = st.button("프랙탈 문장 생성", type="primary")

        if btn:
            st.markdown("### 📜 생성된 프랙탈 텍스트")
            st.markdown("---")
            
            for i in range(5):
                # 프랙탈 엔진 가동
                N1 = get_fractal_noun(st.session_state.nouns, depth=complexity)
                N2 = get_fractal_noun(st.session_state.nouns, depth=1)
                A1 = get_recursive_adj(st.session_state.adjs, depth=complexity)
                V = random.choice(st.session_state.verbs) if st.session_state.verbs else "부유한다"
                Seed = st.session_state.get('search_keyword', '무명')

                templates = [
                    f"**{i+1}.** {A1} **{N1}**만이 {N2} 위를 {V}.",
                    f"**{i+1}.** {Seed}... 그것은 **{N1}**의 닫힌 회로다.",
                    f"**{i+1}.** {N2} 속에서 우리는 끊임없이 {A1} **{N1}**을(를) {V}.",
                    f"**{i+1}.** {A1} {Seed}의 징후가 **{N1}**의 표면으로 떠오른다.",
                    f"**{i+1}.** {N2}이(가) {V} 곳에, 오직 **{N1}**만이 남는다."
                ]
                st.markdown(random.choice(templates))