import streamlit as st
import streamlit.components.v1 as components
from data import FILMS
from storage import load_ratings, save_rating
from recommender import recommend

st.set_page_config(page_title="CinéMatch", page_icon="🎬", layout="centered")

# ── Identification utilisateur via localStorage ──────────────────────────────
# Le JS lit/écrit le UUID dans localStorage du navigateur et le place dans ?_uid=
# Python le récupère depuis l'URL à chaque re-run.
components.html("""
<script>
(function() {
    var pw;
    try { pw = window.parent; } catch(e) { return; }
    if (!pw || pw === window) return;

    function generateUUID() {
        return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
            var r = Math.random() * 16 | 0;
            return (c === 'x' ? r : (r & 0x3 | 0x8)).toString(16);
        });
    }

    var stored = pw.localStorage.getItem('cine_uid');
    var url = new URL(pw.location.href);
    var urlUid = url.searchParams.get('_uid');

    if (stored) {
        if (urlUid !== stored) {
            url.searchParams.set('_uid', stored);
            pw.history.replaceState(null, '', url.toString());
            // uid différent dans l'URL (ex: lien partagé avec l'uid de qqn d'autre) → recharger
            if (urlUid && urlUid !== stored) pw.location.reload();
        }
    } else if (urlUid) {
        // Premier visiteur via lien partagé — adopter l'uid de l'URL
        pw.localStorage.setItem('cine_uid', urlUid);
    } else {
        // Tout nouveau visiteur
        var newUid = generateUUID();
        pw.localStorage.setItem('cine_uid', newUid);
        url.searchParams.set('_uid', newUid);
        pw.location.href = url.toString();
    }
})();
</script>
""", height=0)

# ── Résolution user_id depuis l'URL ─────────────────────────────────────────
if "user_id" not in st.session_state:
    uid = st.query_params.get("_uid", "")
    if not uid:
        st.stop()  # JS n'a pas encore tourné, le reload arrive
    st.session_state.user_id = uid
    st.session_state.ratings = load_ratings(uid)

# ── Init session state ──────────────────────────────────────────────────────
if "index" not in st.session_state:
    st.session_state.index = 0
if "view" not in st.session_state:
    st.session_state.view = "swipe"  # "swipe" | "reco"

# ── Helper: advance to next unrated film ────────────────────────────────────
def next_unrated_index(start: int) -> int | None:
    for i in range(start, len(FILMS)):
        if FILMS[i].id not in st.session_state.ratings:
            return i
    return None


def rate(score: int) -> None:
    film = FILMS[st.session_state.index]
    st.session_state.ratings[film.id] = score
    save_rating(st.session_state.user_id, film.id, score)
    nxt = next_unrated_index(st.session_state.index + 1)
    if nxt is not None:
        st.session_state.index = nxt
    else:
        st.session_state.view = "reco"


def skip() -> None:
    nxt = next_unrated_index(st.session_state.index + 1)
    if nxt is not None:
        st.session_state.index = nxt


# ── Handle key action injected by JS ────────────────────────────────────────
params = st.query_params
if "action" in params:
    action = params["action"]
    del st.query_params["action"]  # préserve _uid dans l'URL
    if action == "oui":
        rate(1)
    elif action == "non":
        rate(-1)
    elif action == "neutre":
        rate(0)
    elif action == "skip":
        skip()
    st.rerun()

# ── Header ───────────────────────────────────────────────────────────────────
st.title("🎬 CinéMatch")

rated_count = len(st.session_state.ratings)
liked_count = sum(1 for v in st.session_state.ratings.values() if v == 1)

col_prog, col_nav = st.columns([3, 1])
with col_prog:
    st.progress(rated_count / len(FILMS), text=f"{rated_count} / {len(FILMS)} films évalués")
with col_nav:
    if st.button("💡 Recommandations" if st.session_state.view == "swipe" else "← Retour au swipe"):
        st.session_state.view = "reco" if st.session_state.view == "swipe" else "swipe"
        st.rerun()

st.divider()

# ── SWIPE VIEW ───────────────────────────────────────────────────────────────
if st.session_state.view == "swipe":
    idx = next_unrated_index(st.session_state.index)
    if idx is None:
        st.success("🎉 Tous les films ont été évalués !")
        st.session_state.view = "reco"
        st.rerun()
    else:
        st.session_state.index = idx
        film = FILMS[idx]

        # Film card
        st.markdown(f"## {film.title} ({film.year})")
        st.markdown(f"**Genre :** {film.genre} &nbsp;|&nbsp; **Réalisateur :** {film.director}")
        st.markdown(f"> {film.synopsis}")

        st.markdown("---")
        st.markdown("**Raccourcis :** `O` J'ai aimé &nbsp; `N` Je n'ai pas aimé &nbsp; `Espace` Neutre &nbsp; `Tab` Pas encore vu")

        # Buttons
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            if st.button("👍 Oui (O)", use_container_width=True, key="btn_oui"):
                rate(1); st.rerun()
        with b2:
            if st.button("👎 Non (N)", use_container_width=True, key="btn_non"):
                rate(-1); st.rerun()
        with b3:
            if st.button("😐 Neutre (Espace)", use_container_width=True, key="btn_neutre"):
                rate(0); st.rerun()
        with b4:
            if st.button("⏭ Pas vu (Tab)", use_container_width=True, key="btn_skip"):
                skip(); st.rerun()

        # Keyboard shortcut JS — injects key action via query param (préserve _uid)
        components.html("""
<script>
(function() {
    function getParentWindow() {
        try { return window.parent; } catch(e) { return null; }
    }
    function sendAction(action) {
        var pw = getParentWindow();
        if (!pw) return;
        var url = new URL(pw.location.href);
        url.searchParams.set('action', action);
        pw.history.replaceState(null, '', url.toString());
        pw.location.reload();
    }
    document.addEventListener('keydown', function(e) {
        var tag = document.activeElement ? document.activeElement.tagName : '';
        if (tag === 'INPUT' || tag === 'TEXTAREA') return;
        if (e.key === 'o' || e.key === 'O') { e.preventDefault(); sendAction('oui'); }
        else if (e.key === 'n' || e.key === 'N') { e.preventDefault(); sendAction('non'); }
        else if (e.key === ' ') { e.preventDefault(); sendAction('neutre'); }
        else if (e.key === 'Tab') { e.preventDefault(); sendAction('skip'); }
    }, true);
    window.addEventListener('keydown', function(e) {
        var tag = document.activeElement ? document.activeElement.tagName : '';
        if (tag === 'INPUT' || tag === 'TEXTAREA') return;
        if (e.key === 'o' || e.key === 'O') { e.preventDefault(); sendAction('oui'); }
        else if (e.key === 'n' || e.key === 'N') { e.preventDefault(); sendAction('non'); }
        else if (e.key === ' ') { e.preventDefault(); sendAction('neutre'); }
        else if (e.key === 'Tab') { e.preventDefault(); sendAction('skip'); }
    }, true);
})();
</script>
""", height=0)

        if rated_count >= 10:
            st.info(f"💡 {liked_count} films aimés — clique sur 'Recommandations' pour les voir")

# ── RECO VIEW ────────────────────────────────────────────────────────────────
else:
    if liked_count == 0:
        st.warning("Évalue au moins quelques films avec 👍 pour obtenir des recommandations.")
    else:
        st.subheader("🍿 Films recommandés pour toi")
        st.caption(f"Basé sur {liked_count} film(s) aimé(s) sur {rated_count} évalués")

        recs = recommend(st.session_state.ratings, n=15)
        if not recs:
            st.info("Pas encore assez de données — reviens après quelques swipes !")
        else:
            for film, score in recs:
                with st.container(border=True):
                    c1, c2 = st.columns([4, 1])
                    with c1:
                        st.markdown(f"**{film.title}** ({film.year})")
                        st.markdown(f"*{film.genre}* — {film.director}")
                        st.caption(film.synopsis)
                    with c2:
                        pct = min(int(score * 100 / 1.5 * 100), 100)
                        st.metric("Score", f"{pct}%")

        st.divider()

        st.subheader("📊 Tes goûts par genre")
        from collections import Counter
        from data import FILMS as ALL_FILMS
        liked_genres = Counter(
            f.genre for f in ALL_FILMS
            if st.session_state.ratings.get(f.id) == 1
        )
        if liked_genres:
            import pandas as pd
            df = pd.DataFrame(liked_genres.most_common(), columns=["Genre", "Films aimés"])
            st.bar_chart(df.set_index("Genre"))
