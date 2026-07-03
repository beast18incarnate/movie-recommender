import streamlit as st
import pickle
import pandas as pd
import requests

# ----------------------------------------------------------------------------
# PAGE CONFIG (must be first Streamlit call)
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="CineMatch | Movie Recommender",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# CUSTOM CSS — card layout, hover zoom, gradient overlay, fonts
# ----------------------------------------------------------------------------
st.markdown("""
    <style>
        /* Overall page */
        .stApp {
            background: linear-gradient(180deg, #0b0f19 0%, #10141f 100%);
        }

        /* Hide default Streamlit chrome for a cleaner look */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}

        /* Title area */
        .app-title {
            font-size: 2.6rem;
            font-weight: 800;
            background: linear-gradient(90deg, #ff4b6e, #ff9a3c);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0rem;
        }
        .app-subtitle {
            color: #9aa4b2;
            font-size: 1rem;
            margin-top: -0.5rem;
            margin-bottom: 1.8rem;
        }

        /* Recommend button */
        div.stButton > button {
            background: linear-gradient(90deg, #ff4b6e, #ff9a3c);
            color: white;
            font-weight: 700;
            border: none;
            border-radius: 10px;
            padding: 0.6rem 1.8rem;
            transition: transform 0.15s ease, box-shadow 0.15s ease;
        }
        div.stButton > button:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 20px rgba(255, 75, 110, 0.35);
            color: white;
        }

        /* Movie card */
        .movie-card {
            position: relative;
            border-radius: 14px;
            overflow: hidden;
            box-shadow: 0 6px 18px rgba(0,0,0,0.45);
            transition: transform 0.25s ease, box-shadow 0.25s ease;
            margin-bottom: 0.6rem;
        }
        .movie-card:hover {
            transform: translateY(-6px) scale(1.03);
            box-shadow: 0 14px 30px rgba(255, 75, 110, 0.25);
        }
        .movie-card img {
            width: 100%;
            display: block;
            border-radius: 14px;
        }

        /* Rating badge on poster */
        .rating-badge {
            position: absolute;
            top: 8px;
            right: 8px;
            background: rgba(0,0,0,0.75);
            color: #ffd166;
            font-size: 0.78rem;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 20px;
            backdrop-filter: blur(4px);
        }

        /* Movie title under card */
        .movie-title {
            color: #e8ebf0;
            font-size: 0.92rem;
            font-weight: 600;
            margin-top: 0.4rem;
            line-height: 1.25rem;
            min-height: 2.5rem;
        }

        /* Selectbox label */
        .stSelectbox label {
            color: #cfd6e0 !important;
            font-weight: 600;
        }
    </style>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# DATA LOADING
# ----------------------------------------------------------------------------
@st.cache_data
def load_data():
    movies_dict = pickle.load(open('movie_dict.pkl', 'rb'))
    movies = pd.DataFrame(movies_dict)
    similarity = pickle.load(open('similarity.pkl', 'rb'))
    return movies, similarity

movies, similarity = load_data()

# ----------------------------------------------------------------------------
# TMDB HELPERS
# ----------------------------------------------------------------------------
TMDB_API_KEY = st.secrets["TMDB_API_KEY"]
PLACEHOLDER_POSTER = "https://placehold.co/500x750/1a1f2e/9aa4b2?text=No+Poster"

@st.cache_data(show_spinner=False)
def fetch_movie_details(movie_id):
    """Fetch poster + rating for a movie_id. Cached so repeat lookups are instant."""
    try:
        url = f"https://api.themoviedb.org/3/movie/{movie_id}?api_key={TMDB_API_KEY}&language=en-US"
        response = requests.get(url, timeout=10)
        data = response.json()
        poster = (
            "https://image.tmdb.org/t/p/w500" + data["poster_path"]
            if data.get("poster_path") else PLACEHOLDER_POSTER
        )
        rating = round(data.get("vote_average", 0), 1)
        return poster, rating
    except Exception:
        return PLACEHOLDER_POSTER, None


def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:6]

    results = []
    for i in movies_list:
        movie_id = movies.iloc[i[0]].movie_id
        title = movies.iloc[i[0]].title
        poster, rating = fetch_movie_details(movie_id)
        results.append({"title": title, "poster": poster, "rating": rating})
    return results


def render_card(movie):
    rating_html = (
        f'<div class="rating-badge">⭐ {movie["rating"]}</div>' if movie["rating"] else ""
    )
    st.markdown(f"""
        <div class="movie-card">
            <img src="{movie['poster']}" />
            {rating_html}
        </div>
        <div class="movie-title">{movie['title']}</div>
    """, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------------
st.markdown('<div class="app-title">🎬 CineMatch</div>', unsafe_allow_html=True)
st.markdown('<div class="app-subtitle">Find your next favorite movie, powered by ML.</div>', unsafe_allow_html=True)

col_select, col_button = st.columns([4, 1])
with col_select:
    selected_movie_name = st.selectbox(
        "Select a movie you like:",
        movies['title'].values
    )
with col_button:
    st.write("")  # vertical spacer to align button with selectbox
    st.write("")
    recommend_clicked = st.button('✨ Recommend', use_container_width=True)

if recommend_clicked:
    with st.spinner("Finding movies you'll love..."):
        recommendations = recommend(selected_movie_name)

    st.markdown("### Recommended for you")
    cols = st.columns(5)
    for col, movie in zip(cols, recommendations):
        with col:
            render_card(movie)
