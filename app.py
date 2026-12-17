"""
JARVIS Streamlit Web UI - Groq + Hybrid RAG + Voice
"""
import os
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from utils.logger import get_logger

logger = get_logger("WebApp")

st.set_page_config(
    page_title="JARVIS AI Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Voice Profile Definitions
VOICE_PROFILES = {
    "🎙️ JARVIS Classic": {
        "desc": "Deep British male — calm and authoritative",
        "rate": 0.88,
        "pitch": 0.82,
        "hints": ["Daniel", "Google UK English Male", "Microsoft George", "Arthur"],
        "lang": "en-GB",
        "color": "#00d4ff",
    },
    "👩‍💼 F.R.I.D.A.Y. (Iron Man)": {
        "desc": "Irish female — warm, efficient, futuristic",
        "rate": 1.0,
        "pitch": 1.05,
        "hints": ["Moira", "Google UK English Female", "Microsoft Hazel", "Fiona"],
        "lang": "en-IE",
        "color": "#a78bfa",
    },
    "👨 Male Assistant": {
        "desc": "Natural American male voice",
        "rate": 1.0,
        "pitch": 0.95,
        "hints": ["David", "Google US English", "Microsoft David", "Alex"],
        "lang": "en-US",
        "color": "#34d399",
    },
    "👩 Female Assistant": {
        "desc": "Clear American female voice",
        "rate": 1.0,
        "pitch": 1.1,
        "hints": ["Zira", "Samantha", "Google US English Female", "Microsoft Zira"],
        "lang": "en-US",
        "color": "#f472b6",
    },
}

# Custom CSS
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap');
* { font-family: 'Outfit', sans-serif; }
.stChatMessage { border-radius: 14px; margin-bottom: 8px; border: 1px solid rgba(255,255,255,0.05); }
h1 { color: #00d4ff; font-weight: 800; letter-spacing: -0.5px; }
.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 600;
}
.status-on  { background: rgba(0,255,136,0.12); color: #00ff88; border: 1px solid rgba(0,255,136,0.25); }
.status-off { background: rgba(255,68,68,0.12); color: #ff4444; border: 1px solid rgba(255,68,68,0.25); }
.vp-card {
    border-radius: 12px; padding: 12px 14px; margin-top: 8px;
    border: 1px solid rgba(255,255,255,0.08);
    background: rgba(255,255,255,0.03);
}
.vp-name { font-size: 13px; font-weight: 700; margin-bottom: 2px; }
.vp-desc { font-size: 11px; color: #94a3b8; }
.bars-wrap { display:flex; gap:3px; align-items:center; height:18px; }
.bar { width:3px; border-radius:2px; animation: barPulse 0.75s ease-in-out infinite; }
@keyframes barPulse { 0%,100%{transform:scaleY(1)} 50%{transform:scaleY(2)} }
</style>
"""
st.markdown(_CSS, unsafe_allow_html=True)


# Brain and RAG loaders (cached)
@st.cache_resource(show_spinner="Loading RAG engine...")
def load_rag():
    try:
        from memory.rag import RAGEngine
        rag = RAGEngine()
        logger.info(f"RAG loaded. Chunks: {rag.collection_size()}")
        return rag
    except Exception as e:
        logger.warning(f"RAG unavailable: {e}")
        return None


def load_brain():
    from brain.llm import Brain
    if "brain" not in st.session_state:
        st.session_state.brain = Brain()
    return st.session_state.brain


# TTS helper
def speak_response(text: str, profile_name: str, tts_key: str = ""):
    import uuid as _u
    profile     = VOICE_PROFILES.get(profile_name, VOICE_PROFILES[list(VOICE_PROFILES.keys())[0]])
    rate        = profile["rate"]
    pitch       = profile["pitch"]
    hints_j     = json.dumps(profile["hints"])
    lang        = profile["lang"]
    lang_prefix = lang.split("-")[0]
    clean = text.replace("*","").replace("#","").replace("`","").replace("_","").replace("  "," ").strip()
    clean_js = clean.replace(chr(92), chr(92)+chr(92)).replace('"', chr(92)+'"').replace(chr(10)," ")
    uid = tts_key or str(_u.uuid4())[:8]
    js = (
        "(function(){"
        "var s=window.speechSynthesis;if(!s)return;s.cancel();"
        "var u=new SpeechSynthesisUtterance('" + clean_js + "');"
        "u.lang='" + lang + "';u.rate=" + str(rate) + ";u.pitch=" + str(pitch) + ";"
        "var h=" + hints_j + ";"
        "function pv(vv){for(var i=0;i<h.length;i++){var v=vv.find(function(x){return x.name.indexOf(h[i])>=0&&x.lang.indexOf('en')===0;});if(v)return v;}"
        "return vv.find(function(x){return x.lang.indexOf('" + lang_prefix + "')===0;})||vv.find(function(x){return x.lang.indexOf('en')===0;})||null;}"
        "function ds(){var vv=s.getVoices();if(vv.length>0){var v=pv(vv);if(v)u.voice=v;s.speak(u);}}"
        "if(s.getVoices().length>0)ds();"
        "else s.addEventListener('voiceschanged',function h(){s.removeEventListener('voiceschanged',h);ds();});"
        "})();"
    )
    html = f'<div id="tts_{uid}" style="display:none"></div><script>{js}</script>'
    components.html(html, height=1)


def voice_input_widget():
    """Fully self-contained inline mic widget. No external server needed."""
    voice_html = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body{margin:0;padding:0;background:transparent;font-family:'Outfit',sans-serif;}
.card{
  display:flex;align-items:center;gap:14px;
  background:rgba(15,23,42,0.85);
  border:1px solid rgba(0,212,255,0.22);border-radius:16px;
  padding:10px 16px;min-height:58px;box-sizing:border-box;
}
.orb{
  width:44px;height:44px;border-radius:50%;flex-shrink:0;
  background:linear-gradient(135deg,#10b981,#059669);
  border:2px solid rgba(255,255,255,0.15);
  color:white;font-size:20px;cursor:pointer;
  display:flex;align-items:center;justify-content:center;
  box-shadow:0 0 20px rgba(16,185,129,0.3);
  transition:all 0.25s;outline:none;
}
.orb:hover{transform:scale(1.07);}
.orb.listening{
  background:linear-gradient(135deg,#ef4444,#dc2626);
  box-shadow:0 0 28px rgba(239,68,68,0.55);
  animation:pulse 1.2s ease-in-out infinite alternate;
}
.orb.sending{background:linear-gradient(135deg,#f59e0b,#d97706);}
@keyframes pulse{0%{transform:scale(1)}100%{transform:scale(1.1)}}
.right{flex:1;display:flex;flex-direction:column;gap:3px;min-width:0;}
.row{display:flex;align-items:center;justify-content:space-between;}
.lbl{font-size:11px;font-weight:700;color:#64748b;text-transform:uppercase;letter-spacing:0.8px;}
.tx{font-size:13px;font-weight:500;min-height:18px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}
.tx.idle{color:#64748b;font-style:italic;}
.tx.live{color:#e2e8f0;}
.tx.done{color:#10b981;font-weight:600;}
.tx.err{color:#f87171;font-style:italic;}
.badge{font-size:10px;font-weight:700;padding:2px 8px;border-radius:7px;background:rgba(71,85,105,0.25);color:#94a3b8;}
.badge.listening{background:rgba(239,68,68,0.15);color:#ef4444;}
.badge.done{background:rgba(16,185,129,0.15);color:#10b981;}
.badge.sending{background:rgba(245,158,11,0.15);color:#f59e0b;}
</style>
</head>
<body>
<div class="card">
  <button class="orb" id="orb" title="Click to speak">🎤</button>
  <div class="right">
    <div class="row">
      <div class="lbl" id="lbl">Voice Input</div>
      <div class="badge" id="badge">Standby</div>
    </div>
    <div class="tx idle" id="tx">Click the mic and speak...</div>
  </div>
</div>
<script>
(function(){
  function stPost(m){window.parent.postMessage(m,"*");}
  function stReady(){stPost({type:"streamlit:componentReady",apiVersion:1});}
  function stHeight(h){stPost({type:"streamlit:setFrameHeight",height:h});}
  function stValue(v){stPost({type:"streamlit:setComponentValue",value:v,dataType:"json"});}
  window.addEventListener("message",function(e){if(e.data&&e.data.type==="streamlit:render")stHeight(66);});
  var orb=document.getElementById("orb"),lbl=document.getElementById("lbl"),
      badge=document.getElementById("badge"),tx=document.getElementById("tx");
  var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(!SR){tx.textContent="Speech not supported - use Chrome or Edge";tx.className="tx err";
    orb.style.opacity="0.4";orb.style.cursor="not-allowed";stReady();stHeight(66);return;}
  var recog=null,listening=false,finalTx="",sent=false;
  function makeRecog(){
    recog=new SR();recog.continuous=false;recog.interimResults=true;
    recog.lang="en-US";recog.maxAlternatives=1;
    recog.onstart=function(){listening=true;sent=false;finalTx="";
      orb.className="orb listening";badge.className="badge listening";badge.textContent="Listening";
      lbl.textContent="Speak now...";tx.className="tx live";tx.textContent="Listening...";};
    recog.onresult=function(e){var interim="",fin="";
      for(var i=e.resultIndex;i<e.results.length;i++){var t=e.results[i][0].transcript;
        if(e.results[i].isFinal)fin+=t;else interim+=t;}
      if(fin)finalTx+=fin;tx.textContent=finalTx||interim||"Listening...";};
    recog.onend=function(){listening=false;orb.className="orb";
      if(finalTx.trim()&&!sent){sent=true;tx.className="tx done";tx.textContent=finalTx.trim();
        badge.className="badge sending";badge.textContent="Sending...";lbl.textContent="Sending to JARVIS";
        orb.className="orb sending";stValue(finalTx.trim());setTimeout(resetUI,1500);
      }else if(!finalTx.trim()){badge.className="badge";badge.textContent="Standby";
        lbl.textContent="Voice Input";tx.className="tx err";tx.textContent="No speech - tap mic to retry";
        setTimeout(resetUI,2000);}};
    recog.onerror=function(e){listening=false;orb.className="orb";
      badge.className="badge";badge.textContent="Standby";lbl.textContent="Voice Input";
      if(e.error==="not-allowed"){tx.className="tx err";tx.textContent="Mic blocked - allow in browser settings";}
      else if(e.error==="no-speech"){tx.className="tx err";tx.textContent="No speech - tap mic to retry";setTimeout(resetUI,2000);}
      else{tx.className="tx err";tx.textContent="Error: "+e.error;setTimeout(resetUI,2000);}};
  }
  function resetUI(){orb.className="orb";tx.className="tx idle";tx.textContent="Click the mic and speak...";
    badge.className="badge";badge.textContent="Standby";lbl.textContent="Voice Input";finalTx="";sent=false;}
  makeRecog();
  orb.addEventListener("click",function(){
    if(listening){recog.stop();return;}
    try{recog.abort();}catch(_){}makeRecog();
    try{recog.start();}
    catch(err){tx.className="tx err";tx.textContent="Cannot start: "+err.message;setTimeout(resetUI,2500);}
  });
  stReady();stHeight(66);
})();
</script>
</body>
</html>"""
    return components.html(voice_html, height=66)


def sidebar(brain, rag):
    with st.sidebar:
        st.title("⚡ Control Panel")

        st.markdown("### 🖥️ System Status")
        backend = brain.get_backend().upper()
        bc = "#00d4ff" if backend == "GROQ" else "#ffaa00"
        brain_html = (
            f'<div style="margin-bottom:8px;">'
            f'<span class="status-pill status-on">● Brain: Online</span> '
            f'<span style="color:{bc};font-size:12px;font-weight:700;margin-left:4px;">[{backend}]</span>'
            f'</div>'
        )
        st.markdown(brain_html, unsafe_allow_html=True)

        rag_ok = rag is not None
        rag_cls = "status-on" if rag_ok else "status-off"
        rag_txt = (f"Online (BM25 {'on' if rag._bm25_index else 'off'}, reranker {'on' if rag.reranker else 'off'})" if rag_ok else "Offline")
        st.markdown(f'<div style="margin-bottom:12px;"><span class="status-pill {rag_cls}">● RAG: {rag_txt}</span></div>', unsafe_allow_html=True)

        # Voice Settings
        st.divider()
        st.markdown("### 🎙️ Voice Settings")

        voice_enabled = st.toggle(
            "🔊 Voice Responses",
            value=False,
            help="JARVIS speaks responses aloud"
        )

        profile_name = list(VOICE_PROFILES.keys())[0]
        if voice_enabled:
            profile_name = st.selectbox(
                "Voice Profile",
                list(VOICE_PROFILES.keys()),
                index=0,
            )
            profile = VOICE_PROFILES[profile_name]
            color = profile["color"]

            card_html = (
                f'<div class="vp-card">'
                f'<div class="vp-name" style="color:{color};">{profile_name}</div>'
                f'<div class="vp-desc">{profile["desc"]}</div>'
                f'</div>'
            )
            st.markdown(card_html, unsafe_allow_html=True)

            bars_html = (
                f'<div style="margin-top:8px;padding:6px 0;">'
                f'<div class="bars-wrap" style="justify-content:center">'
                f'<div class="bar" style="height:8px;background:{color};"></div>'
                f'<div class="bar" style="height:16px;background:{color};animation-delay:0.15s;"></div>'
                f'<div class="bar" style="height:6px;background:{color};animation-delay:0.3s;"></div>'
                f'<div class="bar" style="height:14px;background:{color};animation-delay:0.1s;"></div>'
                f'<div class="bar" style="height:10px;background:{color};animation-delay:0.25s;"></div>'
                f'</div></div>'
            )
            st.markdown(bars_html, unsafe_allow_html=True)

        # Memory
        st.divider()
        st.markdown("### 🧠 Memory")
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            brain.clear_history()
            st.session_state.messages = []
            st.session_state.last_voice_tx = ""
            st.rerun()

        # Knowledge Base
        if rag:
            st.divider()
            st.markdown("### 📚 Knowledge Base")
            count = rag.collection_size()

            sources = rag.list_sources()
            if sources:
                st.success(f"✅ {count} chunks across {len(sources)} document(s)")
                st.markdown("**Indexed documents:**")
                for src in sources:
                    fname = os.path.basename(src)
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"📄 `{fname}`")
                    with col2:
                        if st.button("🗑️", key=f"del_{fname}", help=f"Remove {fname} from knowledge base"):
                            removed = rag.delete_file(src)
                            upload_path = os.path.join("data", "uploads", fname)
                            if os.path.exists(upload_path):
                                os.remove(upload_path)
                            st.warning(f"Removed '{fname}' ({removed} chunks).")
                            st.rerun()
            else:
                st.info("📭 No documents indexed yet. Upload one below.")

            if sources:
                if st.button("⚠️ Clear ALL Knowledge", use_container_width=True, type="secondary"):
                    rag.reset()
                    upload_dir = os.path.join("data", "uploads")
                    if os.path.isdir(upload_dir):
                        for f in os.listdir(upload_dir):
                            try:
                                os.remove(os.path.join(upload_dir, f))
                            except Exception:
                                pass
                    st.warning("Knowledge base cleared.")
                    st.rerun()

            st.markdown("**Add a document:**")
            uploaded = st.file_uploader("Upload document", type=["txt", "pdf"], label_visibility="collapsed")
            if uploaded:
                if st.button("📥 Ingest Document", use_container_width=True, type="primary"):
                    safe_name = Path(uploaded.name.replace("\\", "/")).name
                    if uploaded.size > 10 * 1024 * 1024:
                        st.error("Document exceeds the 10 MiB limit.")
                        return voice_enabled, profile_name
                    save_path = os.path.join("data", "uploads", safe_name)
                    os.makedirs("data/uploads", exist_ok=True)
                    with open(save_path, "wb") as f:
                        f.write(uploaded.read())
                    with st.spinner(f"Reading '{uploaded.name}'..."):
                        chunks = rag.ingest_file(save_path, replace=True)
                    st.success(f"✅ '{uploaded.name}' ingested ({chunks} chunks)!")
                    st.rerun()

        st.divider()
        st.caption(f"JARVIS v3.0 • {backend} • RAG {'Online (Hybrid)' if rag_ok else 'Offline'}")

    return voice_enabled, profile_name


def process_message(prompt, brain, voice_enabled, profile_name):
    """Send user message, get + display response, optionally speak."""
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = brain.think(prompt)
            except Exception as e:
                response = f"Error: {e}"
                logger.error(f"Brain error: {e}")
        st.markdown(response)
        st.session_state.messages.append({"role": "assistant", "content": response})

        if voice_enabled:
            speak_response(response, profile_name, tts_key=str(len(response)))


def main():
    st.title("🤖 JARVIS AI Assistant")
    st.caption("Powered by Groq • LangChain • Hybrid RAG • Voice")

    try:
        rag   = load_rag()
        brain = load_brain()
        if rag is not None:
            brain.attach_rag(rag)
    except Exception as e:
        st.error(f"Failed to initialize Brain: {e}")
        st.info("Check your GROQ_API_KEY in .env.local")
        return

    voice_enabled, profile_name = sidebar(brain, rag)

    if "messages" not in st.session_state:
        st.session_state.messages = [{
            "role": "assistant",
            "content": "Hello! I am JARVIS, your personal AI assistant powered by Groq. How can I help you today?"
        }]
    if "last_voice_tx" not in st.session_state:
        st.session_state.last_voice_tx = ""

    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Voice mic input
    if voice_enabled:
        st.markdown("---")
        transcript = voice_input_widget()
        if transcript and transcript.strip():
            if "last_voice_tx" not in st.session_state:
                st.session_state.last_voice_tx = ""
            if transcript.strip() != st.session_state.last_voice_tx:
                st.session_state.last_voice_tx = transcript.strip()
                process_message(transcript.strip(), brain, voice_enabled, profile_name)
                st.rerun()

    # Text input
    if prompt := st.chat_input("Talk to JARVIS..."):
        process_message(prompt, brain, voice_enabled, profile_name)


if __name__ == "__main__":
    main()
