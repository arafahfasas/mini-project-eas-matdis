from __future__ import annotations
import calendar
from datetime import date, datetime
from html import escape
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import streamlit as st
from scheduler import DEFAULT_TEAMS, generate, make_matches

st.set_page_config(page_title="FixtureLab | Tournament Scheduler", page_icon="⚽", layout="wide", initial_sidebar_state="expanded")
st.markdown('''<style>
html,body,[class*="css"],.stApp{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.stApp{background:radial-gradient(ellipse 650px 390px at 12% -12%,rgba(15,133,75,.18),transparent 72%),#0b0f0d;color:#e9f2eb}
.block-container{max-width:1320px;padding-top:2.2rem;padding-bottom:3rem}
[data-testid="stSidebar"]{background:#101612;border-right:1px solid #26332b}
[data-testid="stMetric"]{background:#131b16;border:1px solid #29372e;border-radius:15px;padding:17px}
[data-testid="stMetricValue"]{color:#f1faf3}
h1,h2,h3{letter-spacing:-.035em}
h1{font-weight:750!important}
div.stButton>button[kind="primary"]{background:#26cb79;color:#08140d;border:0;font-weight:700}
div.stButton>button{border-radius:10px;min-height:40px}
[data-testid="stTabs"] button[role="tab"]{font-weight:650}
.hero{padding:25px 29px;background:linear-gradient(105deg,#14271b 0%,#101813 65%);border:1px solid #2b4c36;border-radius:20px;margin-bottom:23px}
.eyebrow{color:#56e49a;font-size:12px;font-weight:800;letter-spacing:.15em;text-transform:uppercase}
.hero h1{font-size:34px;margin:10px 0 6px}.muted{color:#91a59a;font-size:14px}
.calbox{border:1px solid #2a332d;background:#101512;border-radius:18px;padding:18px 18px 22px;margin-top:15px}
.calheader{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px;margin-bottom:8px}
.calheader div{color:#87958b;text-align:center;font-size:11px;font-weight:700;padding:6px 0}
.calgrid{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:5px}
.day{min-height:98px;border:1px solid #29322c;border-radius:10px;padding:9px;background:linear-gradient(145deg,#171c19,#111613);overflow:hidden}
.day.busy{border-color:#256c46;background:linear-gradient(160deg,#17261c 10%,#102719 76%,#155e34)}
.day.empty{opacity:.27}.daynum{font-size:12px;color:#b4c4b8;text-align:right}.daycount{font-weight:750;color:#e5ffec;font-size:14px;margin-top:14px}.daydesc{color:#a1c9af;font-size:11px;margin-top:4px;overflow-wrap:anywhere}
.legend{color:#90a598;font-size:12px;margin-top:13px}
@media(max-width:700px){.day{min-height:70px;padding:5px}.daycount{font-size:11px;margin-top:7px}.daydesc{font-size:9px}.hero h1{font-size:26px}.calgrid,.calheader{gap:3px}}
</style>''', unsafe_allow_html=True)

if 'teams' not in st.session_state: st.session_state.teams = DEFAULT_TEAMS.copy()
if 'result' not in st.session_state: st.session_state.result = None
if 'start_date' not in st.session_state: st.session_state.start_date = date.today()
if 'month_offset' not in st.session_state: st.session_state.month_offset = 0

with st.sidebar:
    st.markdown('### ⚽ FixtureLab')
    st.caption('GRAPH COLORING · GREEDY')
    st.divider()
    st.markdown('**Peserta turnamen**')
    teams_text = st.text_area('Satu klub per baris', value='\n'.join(st.session_state.teams), height=190, key=f"teams_input_{st.session_state.get('reset_count',0)}")
    st.caption('2–20 klub. Data awal memakai 8 klub Liga Inggris sebagai simulasi.')
    st.markdown('**Pengaturan waktu**')
    start_date = st.date_input('Tanggal mulai', value=st.session_state.start_date)
    weekdays = st.multiselect('Hari aktif', options=list(range(7)), default=[0,1,2,3,4,5,6], format_func=lambda x:['Senin','Selasa','Rabu','Kamis','Jumat','Sabtu','Minggu'][x])
    start_hour = st.number_input('Jam mulai (0–23)', min_value=0,max_value=23,value=9)
    duration = st.number_input('Durasi pertandingan/slot (menit)', min_value=30,max_value=300,value=120,step=15)
    gap = st.number_input('Jeda antar-slot (menit)', min_value=0,max_value=180,value=30,step=15)
    slots_per_day = st.number_input('Slot per hari', min_value=1,max_value=8,value=2)
    fields = st.number_input('Jumlah lapangan', min_value=1,max_value=10,value=4)
    if st.button('Generate jadwal',type='primary',width='stretch'):
        try:
            parsed = [t.strip() for t in teams_text.splitlines() if t.strip()]
            result = generate(parsed,start_date,set(weekdays),int(start_hour),int(duration),int(gap),int(slots_per_day),int(fields))
            st.session_state.teams = parsed
            st.session_state.result = result
            st.session_state.start_date = start_date
            st.session_state.month_offset = 0
            st.success('Jadwal berhasil dibuat dan divalidasi.' if not result['issues'] else 'Jadwal dibuat, tetapi validasi menemukan masalah.')
        except ValueError as e: st.error(str(e))
    if st.button('Reset ke contoh awal',width='stretch'):
        st.session_state.teams=DEFAULT_TEAMS.copy();st.session_state.result=None;st.session_state.month_offset=0;st.session_state.reset_count=st.session_state.get('reset_count',0)+1
        st.rerun()
    st.divider()
    st.caption('Data pertandingan sintetis · bukan kalender resmi Premier League.')

result = st.session_state.result
st.markdown('''<div class="hero"><div class="eyebrow">TOURNAMENT SCHEDULING STUDIO</div><h1>Football Fixture Planner</h1><div class="muted">Jadwal tanpa bentrokan klub, dibuat dengan greedy graph coloring. Lihat kalender, graf konflik, dan setiap keputusan algoritma.</div></div>''',unsafe_allow_html=True)
if result is None:
    st.info('Mulai dari panel kiri: atur klub dan waktu, lalu klik **Generate jadwal**. Contoh awal: 8 klub, 28 pertandingan, 4 lapangan.')
    st.subheader('Pratinjau pasangan pertandingan')
    st.dataframe(pd.DataFrame(make_matches(DEFAULT_TEAMS)),hide_index=True,width='stretch')
    st.stop()

schedule = result['schedule']; df=pd.DataFrame(schedule)
cols=st.columns(5)
for col,(label,val) in zip(cols,[('Klub',len(result['teams'])),('Pertandingan',len(result['matches'])),('Warna graf',result['color_count']),('Slot aktual',result['slot_count']),('Konflik',len(result['issues']))]):
    col.metric(label,val)
if result['issues']: st.error('Validasi gagal: '+'; '.join(result['issues']))
else: st.success('Validasi berhasil: seluruh pertandingan terjadwal tepat sekali, tanpa bentrokan klub atau lapangan.')
if result['slot_count'] != result['color_count']:
    st.caption(f"Catatan: {result['color_count']} warna graf menjadi {result['slot_count']} slot waktu setelah pembatasan kapasitas lapangan.")

tab_calendar, tab_schedule, tab_graph, tab_steps, tab_data = st.tabs(['Kalender','Jadwal & ekspor','Graf konflik','Langkah greedy','Data & validasi'])

with tab_calendar:
    nav1, nav2, nav3 = st.columns([1,4,1])
    with nav1:
        if st.button('← Bulan lalu'): st.session_state.month_offset -= 1
    first=date.fromisoformat(df['date'].min())
    base=first.year*12+first.month-1+st.session_state.month_offset
    yr, mo=divmod(base,12); yr+=0;mo+=1
    with nav2: st.markdown(f"<h3 style='text-align:center;margin:3px'>{escape(calendar.month_name[mo])} {yr}</h3>",unsafe_allow_html=True)
    with nav3:
        if st.button('Bulan depan →'): st.session_state.month_offset += 1; st.rerun()
    daily={day:part for day,part in df.groupby('date')}
    cal=calendar.Calendar(firstweekday=0).monthdatescalendar(yr,mo)
    html=['<div class="calbox"><div class="calheader">'+''.join(f'<div>{x}</div>' for x in ['SEN','SEL','RAB','KAM','JUM','SAB','MIN'])+'</div><div class="calgrid">']
    for week in cal:
        for day in week:
            key=day.isoformat(); group=daily.get(key)
            count=0 if group is None else len(group)
            classes='day '+('empty' if day.month!=mo else ('busy' if count else ''))
            content=f'<div class="daynum">{day.day}</div>'
            if count:
                slots=group['slot_id'].nunique()
                content+=f'<div class="daycount">{count} laga</div><div class="daydesc">{slots} slot · {escape(str(group["start_time"].min()))}+</div>'
            html.append(f'<div class="{classes}">{content}</div>')
    html.append('</div><div class="legend">Hijau = hari dengan pertandingan · seluruh tanggal dan pertandingan adalah simulasi</div></div>')
    st.markdown(''.join(html),unsafe_allow_html=True)
    selected=st.selectbox('Lihat pertandingan pada tanggal',sorted(df['date'].unique()),format_func=lambda x:date.fromisoformat(x).strftime('%A, %d %B %Y'))
    st.dataframe(df.loc[df.date==selected,['start_time','end_time','home_team','away_team','field','slot_id']].rename(columns={'start_time':'Mulai','end_time':'Selesai','home_team':'Tuan rumah','away_team':'Tamu','field':'Lapangan','slot_id':'Slot'}),hide_index=True,width='stretch')

with tab_schedule:
    st.subheader('Jadwal pertandingan')
    team_filter=st.selectbox('Filter klub',['Semua klub']+result['teams'])
    view=df if team_filter=='Semua klub' else df[(df.home_team==team_filter)|(df.away_team==team_filter)]
    st.dataframe(view[['match_id','date','start_time','end_time','home_team','away_team','field','color','slot_id']],hide_index=True,width='stretch')
    exported=df.copy();exported['validation_status']='VALID' if not result['issues'] else 'INVALID'
    st.download_button('↓ Unduh jadwal CSV',exported.to_csv(index=False).encode('utf-8-sig'),file_name='jadwal_turnamen.csv',mime='text/csv',width='stretch')

with tab_graph:
    g=result['graph']; st.subheader('Graf konflik pertandingan')
    st.caption('Vertex = pertandingan. Edge = dua pertandingan berbagi klub. Warna = slot hasil greedy, bukan warna klub.')
    pos=nx.spring_layout(g,seed=23,iterations=80)
    edge_x=[];edge_y=[]
    for a,b in g.edges:
        edge_x += [pos[a][0],pos[b][0],None];edge_y += [pos[a][1],pos[b][1],None]
    fig=go.Figure()
    fig.add_trace(go.Scatter(x=edge_x,y=edge_y,mode='lines',line=dict(width=.7,color='rgba(135,164,144,.25)'),hoverinfo='skip',showlegend=False))
    palette=['#29d782','#52a8f2','#e4b654','#ec7770','#a78bfa','#44c5c1','#f38ac8','#d0dc72','#f5a45d','#82b5aa']
    nodes=list(g.nodes)
    fig.add_trace(go.Scatter(x=[pos[n][0] for n in nodes],y=[pos[n][1] for n in nodes],mode='markers+text',text=nodes,textposition='top center',textfont=dict(size=10,color='#dce9df'),marker=dict(size=16,color=[palette[(result['colors'][n]-1)%len(palette)] for n in nodes],line=dict(width=1,color='#0a120c')),customdata=[g.nodes[n]['label']+f" | warna {result['colors'][n]}" for n in nodes],hovertemplate='%{customdata}<extra></extra>',showlegend=False))
    fig.update_layout(height=540,margin=dict(l=5,r=5,t=15,b=5),paper_bgcolor='#101512',plot_bgcolor='#101512',xaxis=dict(visible=False),yaxis=dict(visible=False),dragmode='pan')
    st.plotly_chart(fig,width='stretch',config={'displayModeBar':True})
    st.caption(f"Graf: {g.number_of_nodes()} vertex, {g.number_of_edges()} edge. Layout bersifat ilustratif; struktur konflik dihitung dari data pertandingan.")
    st.dataframe(pd.DataFrame([{'match_id':n,'pertandingan':g.nodes[n]['label'],'degree':g.degree[n],'tetangga':', '.join(sorted(g.neighbors(n))),'warna':result['colors'][n]} for n in nodes]),hide_index=True,width='stretch')

with tab_steps:
    st.subheader('Audit proses greedy')
    st.write('Urutan: derajat terbesar terlebih dahulu, jika sama gunakan match_id menaik. Setiap vertex mendapat warna positif terkecil yang belum digunakan tetangga yang sudah diwarnai.')
    step=st.slider('Lihat iterasi',1,len(result['steps']),1)
    item=result['steps'][step-1]; lookup={m['match_id']:m for m in result['matches']}; m=lookup[item['match_id']]
    a,b,c=st.columns(3)
    a.metric('Iterasi',item['step']);b.metric('Derajat',item['degree']);c.metric('Warna dipilih',item['chosen_color'])
    st.markdown(f"**{escape(m['home_team'])} vs {escape(m['away_team'])}** · {item['match_id']}")
    st.info(f"Warna tetangga yang sudah dipakai: {item['blocked_colors']}. {item['reason']}")
    st.dataframe(pd.DataFrame(result['steps']),hide_index=True,width='stretch')

with tab_data:
    st.subheader('Data dan hasil pemeriksaan')
    st.write('**Peserta:** '+', '.join(result['teams']))
    st.dataframe(pd.DataFrame(result['matches']),hide_index=True,width='stretch')
    st.write(f"**Pemeriksaan:** {'LULUS' if not result['issues'] else 'GAGAL'}")
    st.write(f"- Total pertandingan: {len(result['matches'])} | Total edge konflik: {result['graph'].number_of_edges()}")
    st.write(f"- Jumlah warna greedy: {result['color_count']} | Slot aktual setelah alokasi: {result['slot_count']}")
    st.write('- Jumlah slot minimum tidak diklaim optimal tanpa pembuktian. Waktu istirahat klub dan stadion resmi tidak dimodelkan.')
    st.caption('Sumber metode: Aplikasi_Teori_Graf_ok.pdf, halaman 24–32. Data pertandingan dan tanggal bersifat sintetis.')
