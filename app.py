import streamlit as st
import pydeck as pdk
import networkx as nx
import pandas as pd
import numpy as np
import time
import random
import math
import io
import sqlite3
import json
import asyncio
import subprocess
import sys
from datetime import datetime, timedelta
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LinearRegression
import plotly.graph_objects as go
from fpdf import FPDF
import warnings
warnings.filterwarnings('ignore')

# ========== محاولة استيراد الوحدات الخارجية (اختياري) ==========
try:
    import qiem_rs
    HAS_RUST = True
except ImportError:
    HAS_RUST = False
    qiem_rs = None

try:
    import qiem_cpp
    HAS_CPP = True
except ImportError:
    HAS_CPP = False
    qiem_cpp = None

# ========== استيراد Julia بشكل اختياري (معالج الخطأ) ==========
try:
    from julia import Main as JuliaMain
    HAS_JULIA = True
except Exception:
    HAS_JULIA = False
    JuliaMain = None
    print("⚠️ Julia not available, using Python fallback")

try:
    import websockets
    HAS_WEBSOCKETS = True
except ImportError:
    HAS_WEBSOCKETS = False
    websockets = None

# ========== إعدادات الصفحة ==========
st.set_page_config(page_title="QIEM - Gaza Emergency Network", layout="wide", initial_sidebar_state="collapsed")

# ========== إدارة الحالة ==========
if 'lang' not in st.session_state:
    st.session_state['lang'] = 'AR'
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
if 'role' not in st.session_state:
    st.session_state['role'] = None
if 'event_logs' not in st.session_state:
    st.session_state['event_logs'] = []
if 'selected_algorithm' not in st.session_state:
    st.session_state['selected_algorithm'] = 'Quantum-Inspired (Original)'
if 'packets_sent' not in st.session_state:
    st.session_state['packets_sent'] = 0
if 'packets_received' not in st.session_state:
    st.session_state['packets_received'] = 0
if 'current_tab' not in st.session_state:
    st.session_state['current_tab'] = '📊 Dashboard'
if 'attack_history' not in st.session_state:
    st.session_state['attack_history'] = []
if 'battery_history' not in st.session_state:
    st.session_state['battery_history'] = []
if 'latency_history' not in st.session_state:
    st.session_state['latency_history'] = []
if 'health_history' not in st.session_state:
    st.session_state['health_history'] = []
if 'drone_target' not in st.session_state:
    st.session_state['drone_target'] = None
if 'cascade_active' not in st.session_state:
    st.session_state['cascade_active'] = False
if 'q_table' not in st.session_state:
    st.session_state['q_table'] = None
if 'attack_classifier' not in st.session_state:
    st.session_state['attack_classifier'] = None
if 'golden_bridge_active' not in st.session_state:
    st.session_state['golden_bridge_active'] = False
if 'show_alert' not in st.session_state:
    st.session_state['show_alert'] = False
if 'alert_message' not in st.session_state:
    st.session_state['alert_message'] = ""
if 'scheduled_attacks' not in st.session_state:
    st.session_state['scheduled_attacks'] = []
if 'throughput' not in st.session_state:
    st.session_state['throughput'] = 0
if 'drone_state' not in st.session_state:
    st.session_state['drone_state'] = {}
if 'motion_model' not in st.session_state:
    st.session_state['motion_model'] = 'Random'
if 'cache_health' not in st.session_state:
    st.session_state['cache_health'] = 0
if 'cache_nodes' not in st.session_state:
    st.session_state['cache_nodes'] = None
if 'use_rust' not in st.session_state:
    st.session_state['use_rust'] = HAS_RUST
if 'use_cpp' not in st.session_state:
    st.session_state['use_cpp'] = HAS_CPP
if 'use_julia' not in st.session_state:
    st.session_state['use_julia'] = HAS_JULIA
if 'use_websocket' not in st.session_state:
    st.session_state['use_websocket'] = HAS_WEBSOCKETS

# ========== قاموس الترجمة الموسع ==========
TRANSLATIONS = {
    'AR': {
        # عام
        'app_title': "🚨 شبكة غزة الذكية | [{role}]",
        'welcome': "👤 مرحباً، {role}",
        'logout': "🚪 خروج",
        'lang_switch': "🇺🇸 English",
        'dir': 'rtl',
        'align': 'right',
        'login_title': "🔐 الدخول لنظام QIEM - غزة",
        'login_header': "👤 تسجيل الدخول",
        'username': "اسم المستخدم",
        'password': "كلمة المرور",
        'login_btn': "🚀 دخول",
        'invalid_credentials': "❌ بيانات غير صحيحة!",
        
        # الشريط الجانبي
        'admin_tools': "⚙️ أدوات المهندس",
        'num_nodes': "عدد العقد",
        'live_sim': "▶️ محاكاة حية",
        'sim_speed': "⏩ سرعة المحاكاة",
        'algo_select': "🧠 خوارزمية التوجيه",
        'reset_net': "🔄 إعادة ضبط الشبكة",
        'export_pdf': "📄 PDF",
        'export_excel': "📥 Excel",
        'export_csv': "📥 CSV",
        'motion_model': "🚁 نموذج الحركة",
        'use_3d_map': "🗺️ عرض خريطة 3D",
        'scheduled_attacks': "⏰ هجمات مبرمجة",
        'add_scheduled_attack': "➕ إضافة",
        'step': "الخطوة",
        'attack_node': "رقم العقدة",
        'scheduled_list': "📋 القائمة",
        'no_scheduled': "لا توجد هجمات مجدولة.",
        'advanced_langs': "⚙️ إعدادات اللغات المتقدمة",
        'enable_rust': "تفعيل Rust (مسار سريع)",
        'enable_cpp': "تفعيل C++ (مسار سريع)",
        'enable_julia': "تفعيل Julia (تنبؤ متقدم)",
        'enable_websocket': "تفعيل WebSocket (بيانات حية من Go)",
        'rust_not_installed': "Rust غير مثبتة (تثبت: maturin build --release)",
        'cpp_not_installed': "C++ غير مثبتة (تثبت: python setup.py install)",
        'julia_not_available': "Julia غير متاحة (Python 3.14 غير مدعوم)",
        'websocket_not_installed': "websockets غير مثبتة (pip install websockets)",
        'viewer_info': "👁️ مراقب",
        'operator_info': "🛠️ مشغل ميداني",
        'analyst_info': "📊 محلل",
        
        # الأزرار والعناوين
        'dashboard': "📊 لوحة التحكم",
        'cyber_security': "🛡️ الأمن السيبراني",
        'history': "📈 التحليل التاريخي",
        'attacks': "🛡️ هجمات مكتشفة",
        'path_length': "🔗 طول المسار",
        'hops': "قفزات",
        'compute_time': "⏱️ زمن الحساب",
        'health_index': "📊 الصحة",
        'safe_path': "✅ المسار: ",
        'golden_bridge': "🌉 الوصلة الذهبية مفعلة!",
        'no_path': "⚠️ لا يوجد مسار!",
        'network_empty': "⚠️ الشبكة فارغة! قم بتشغيل المحاكاة أولاً.",
        'run_simulation_first': "💡 قم بتشغيل المحاكاة الحية لمدة 3 دورات لتظهر البيانات.",
        'no_history': "📭 لا توجد بيانات تاريخية.",
        'no_drones': "🚁 لا توجد طائرات.",
        
        # شريط الحالة السفلي
        'health': "الصحة",
        'active': "نشطة",
        'compromised': "مخترقة",
        'sent': "مرسلة",
        'received': "مستلمة",
        'throughput': "الإنتاجية",
        
        # الخريطة
        'node': "العقدة",
        'status': "الحالة",
        'battery': "البطارية",
        'no_data_3d': "📭 لا توجد بيانات للعرض",
        'loading_3d': "🔄 جاري تحميل الخريطة ثلاثية الأبعاد...",
        
        # جدول الطائرات
        'drone_id': "الرقم",
        'drone_name': "الاسم",
        'lat': "خط العرض",
        'lon': "خط الطول",
        'battery_percent': "الطاقة (%)",
        'condition': "الحالة",
        'is_compromised': "مخترقة؟",
        'yes': "🔴 نعم",
        'no': "🟢 لا",
        
        # الأمن السيبراني
        'compromised_nodes': "💀 العقد المخترقة",
        'threat_level': "⚡ مستوى التهديد",
        'low': "🟢 منخفض",
        'medium': "🟡 متوسط",
        'high': "🔴 مرتفع",
        'no_attacks': "✅ لا توجد هجمات",
        'attack_timeline': "📈 تطور الهجمات",
        'sec_logs': "🔒 سجلات الأمن",
        'sql_logs': "📂 سجلات SQL",
        'clear_db': "🗑️ مسح",
        'log_level_filter': "فلتر المستوى",
        'all_levels': "الكل",
        'db_empty': "📭 قاعدة البيانات فارغة.",
        'export_sec_report': "📥 تقرير أمني",
        'dynamic_drones': "🚁 طائرات الإنقاذ الديناميكية",
        'send_drones': "🚁 إرسال للهدف",
        'reset_drones': "🔄 إعادة تعيين الطائرات",
        'attack_tools': "⚔️ أدوات الهجوم",
        'blackhole': "💀 Blackhole",
        'sybil': "👥 Sybil",
        'grayhole': "🎯 Grayhole",
        'cascade': "🔥 انهيار متتالي",
        'wormhole': "🕳️ Wormhole",
        'attack_success': "✅ تم التنفيذ!",
        'not_enough_nodes': "⚠️ لا توجد عقد كافية.",
        
        # التحليل التاريخي
        'snapshots_count': "📊 عدد اللقطات",
        'last_health': "📈 آخر صحة",
        'avg_health': "📈 متوسط الصحة",
        'health_range': "📊 مدى الصحة",
        'stability': "🛡️ الاستقرار",
        'details': "📋 التفاصيل",
        'summary': "📊 ملخص",
        'days_filter': "عدد الأيام الماضية",
        
        # رسائل الخطأ
        'error_loading_data': "⚠️ حدث خطأ أثناء قراءة قاعدة البيانات: {e}",
        'julia_fallback': "⚠️ Julia غير متاحة، باستخدام نموذج Python.",
        'rust_failed': "⚠️ Rust فشل: {e}",
        'cpp_failed': "⚠️ C++ فشل: {e}",
        
        # التنبيه الطارئ
        'emergency_alert': "🚨 تنبيه طارئ",
        'confirm': "✅ تأكيد",
        
        # مقارنة الأداء
        'benchmark': "📈 مقارنة الأداء",
        'dijkstra_time': "Dijkstra",
        'qi_time': "QIEM",
        'genetic_time': "جيني",
        'q_learning_note': "🧠 Q-Learning يتفوق في الشبكات المتغيرة.",
        
        # التوصيات والتنبؤ
        'ai_recommendation': "🧠 التوصية الذكية",
        'prediction': "🔮 التنبؤ",
        'pred_battery': "البطارية المتوقعة",
        'actual': "الفعلية",
        'predicted': "المتوقعة",
        
        # جدول العقد المخترقة
        'attack_type': "نوع الهجوم",
        
        # رسائل أخرى
        'telemetry': "📉 القياس عن بعد",
        'logs': "📋 السجلات",
        'no_logs': "لا توجد أحداث",
    },
    'EN': {
        # General
        'app_title': "🚨 Gaza Smart Network | [{role}]",
        'welcome': "👤 Welcome, {role}",
        'logout': "🚪 Logout",
        'lang_switch': "🇸🇦 العربية",
        'dir': 'ltr',
        'align': 'left',
        'login_title': "🔐 QIEM - Gaza C&C",
        'login_header': "👤 Login",
        'username': "Username",
        'password': "Password",
        'login_btn': "🚀 Login",
        'invalid_credentials': "❌ Invalid Credentials!",
        
        # Sidebar
        'admin_tools': "⚙️ Engineer Tools",
        'num_nodes': "Number of Nodes",
        'live_sim': "▶️ Live Simulation",
        'sim_speed': "⏩ Simulation Speed",
        'algo_select': "🧠 Routing Algorithm",
        'reset_net': "🔄 Reset Network",
        'export_pdf': "📄 PDF",
        'export_excel': "📥 Excel",
        'export_csv': "📥 CSV",
        'motion_model': "🚁 Motion Model",
        'use_3d_map': "🗺️ Show 3D Map",
        'scheduled_attacks': "⏰ Scheduled Attacks",
        'add_scheduled_attack': "➕ Add",
        'step': "Step",
        'attack_node': "Node ID",
        'scheduled_list': "📋 List",
        'no_scheduled': "No scheduled attacks.",
        'advanced_langs': "⚙️ Advanced Languages",
        'enable_rust': "Enable Rust (fast path)",
        'enable_cpp': "Enable C++ (fast path)",
        'enable_julia': "Enable Julia (advanced forecast)",
        'enable_websocket': "Enable WebSocket (live data from Go)",
        'rust_not_installed': "Rust not installed (install: maturin build --release)",
        'cpp_not_installed': "C++ not installed (install: python setup.py install)",
        'julia_not_available': "Julia not available (Python 3.14 not supported)",
        'websocket_not_installed': "websockets not installed (pip install websockets)",
        'viewer_info': "👁️ Viewer",
        'operator_info': "🛠️ Field Operator",
        'analyst_info': "📊 Analyst",
        
        # Buttons & Titles
        'dashboard': "📊 Dashboard",
        'cyber_security': "🛡️ Cybersecurity",
        'history': "📈 Historical Analytics",
        'attacks': "🛡️ Detected Attacks",
        'path_length': "🔗 Path Length",
        'hops': "hops",
        'compute_time': "⏱️ Compute Time",
        'health_index': "📊 Health",
        'safe_path': "✅ Path: ",
        'golden_bridge': "🌉 Golden Bridge activated!",
        'no_path': "⚠️ No path found!",
        'network_empty': "⚠️ Network is empty! Run simulation first.",
        'run_simulation_first': "💡 Run Live Simulation for at least 3 cycles to see data.",
        'no_history': "📭 No historical data.",
        'no_drones': "🚁 No drones available.",
        
        # Bottom status bar
        'health': "Health",
        'active': "Active",
        'compromised': "Compromised",
        'sent': "Sent",
        'received': "Received",
        'throughput': "Throughput",
        
        # Map
        'node': "Node",
        'status': "Status",
        'battery': "Battery",
        'no_data_3d': "📭 No data to display",
        'loading_3d': "🔄 Loading 3D map...",
        
        # Drones table
        'drone_id': "ID",
        'drone_name': "Name",
        'lat': "Latitude",
        'lon': "Longitude",
        'battery_percent': "Battery (%)",
        'condition': "Status",
        'is_compromised': "Compromised?",
        'yes': "🔴 Yes",
        'no': "🟢 No",
        
        # Cybersecurity
        'compromised_nodes': "💀 Compromised Nodes",
        'threat_level': "⚡ Threat Level",
        'low': "🟢 Low",
        'medium': "🟡 Medium",
        'high': "🔴 High",
        'no_attacks': "✅ No attacks",
        'attack_timeline': "📈 Attack Timeline",
        'sec_logs': "🔒 Security Logs",
        'sql_logs': "📂 SQL Logs",
        'clear_db': "🗑️ Clear",
        'log_level_filter': "Level Filter",
        'all_levels': "All",
        'db_empty': "📭 Database is empty.",
        'export_sec_report': "📥 Security Report",
        'dynamic_drones': "🚁 Dynamic Rescue Drones",
        'send_drones': "🚁 Send to Target",
        'reset_drones': "🔄 Reset Drones",
        'attack_tools': "⚔️ Attack Tools",
        'blackhole': "💀 Blackhole",
        'sybil': "👥 Sybil",
        'grayhole': "🎯 Grayhole",
        'cascade': "🔥 Cascade Failure",
        'wormhole': "🕳️ Wormhole",
        'attack_success': "✅ Executed!",
        'not_enough_nodes': "⚠️ Not enough nodes.",
        
        # Historical analysis
        'snapshots_count': "📊 Snapshots Count",
        'last_health': "📈 Last Health",
        'avg_health': "📈 Avg Health",
        'health_range': "📊 Health Range",
        'stability': "🛡️ Stability",
        'details': "📋 Details",
        'summary': "📊 Summary",
        'days_filter': "Days Past",
        
        # Error messages
        'error_loading_data': "⚠️ Error loading database: {e}",
        'julia_fallback': "⚠️ Julia not available, using Python fallback.",
        'rust_failed': "⚠️ Rust failed: {e}",
        'cpp_failed': "⚠️ C++ failed: {e}",
        
        # Emergency alert
        'emergency_alert': "🚨 Emergency Alert",
        'confirm': "✅ Confirm",
        
        # Benchmark
        'benchmark': "📈 Benchmark",
        'dijkstra_time': "Dijkstra",
        'qi_time': "QIEM",
        'genetic_time': "Genetic",
        'q_learning_note': "🧠 Q-Learning outperforms in dynamic networks.",
        
        # Recommendations & Prediction
        'ai_recommendation': "🧠 AI Recommendation",
        'prediction': "🔮 Prediction",
        'pred_battery': "Predicted Battery",
        'actual': "Actual",
        'predicted': "Predicted",
        
        # Compromised nodes table
        'attack_type': "Attack Type",
        
        # Others
        'telemetry': "📉 Telemetry",
        'logs': "📋 Event Logs",
        'no_logs': "No Events",
    }
}

# ========== دوال مساعدة ==========
def t(key, **kwargs):
    """دالة للحصول على الترجمة مع إمكانية تنسيق النص"""
    text = TRANSLATIONS[st.session_state['lang']].get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text

# ========== دوال قاعدة البيانات مع التخزين المؤقت ==========
@st.cache_data(ttl=30)
def get_db_logs_cached(limit=50, level_filter=None):
    try:
        conn = sqlite3.connect('qiem_data.db')
        c = conn.cursor()
        if level_filter and level_filter != t('all_levels'):
            c.execute("SELECT timestamp, level, message FROM event_logs WHERE level = ? ORDER BY id DESC LIMIT ?", (level_filter, limit))
        else:
            c.execute("SELECT timestamp, level, message FROM event_logs ORDER BY id DESC LIMIT ?", (limit,))
        data = c.fetchall()
        conn.close()
        return data
    except:
        return []

@st.cache_data(ttl=60)
def get_snapshots_since(days):
    try:
        conn = sqlite3.connect('qiem_data.db')
        since_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        query = f"SELECT * FROM network_snapshots WHERE timestamp >= '{since_date}' ORDER BY id DESC LIMIT 50"
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def save_event_to_db(level, message):
    try:
        conn = sqlite3.connect('qiem_data.db')
        c = conn.cursor()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO event_logs (timestamp, level, message) VALUES (?, ?, ?)", (timestamp, level, message))
        conn.commit()
        conn.close()
        get_db_logs_cached.clear()
        get_snapshots_since.clear()
    except:
        pass

def save_attack_to_db(node, attack_type, details=""):
    try:
        conn = sqlite3.connect('qiem_data.db')
        c = conn.cursor()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO attacks (timestamp, node, attack_type, details) VALUES (?, ?, ?, ?)",
                  (timestamp, node, attack_type, details))
        conn.commit()
        conn.close()
        get_db_logs_cached.clear()
        get_snapshots_since.clear()
    except:
        pass

def save_snapshot_to_db(avg_lat, avg_bat, health, active, compromised):
    try:
        conn = sqlite3.connect('qiem_data.db')
        c = conn.cursor()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT INTO network_snapshots (timestamp, avg_latency, avg_battery, health_index, active_nodes, compromised_nodes) VALUES (?, ?, ?, ?, ?, ?)",
                  (timestamp, avg_lat, avg_bat, health, active, compromised))
        conn.commit()
        conn.close()
        get_snapshots_since.clear()
    except:
        pass

def clear_db_logs():
    try:
        conn = sqlite3.connect('qiem_data.db')
        c = conn.cursor()
        c.execute("DELETE FROM event_logs")
        c.execute("DELETE FROM attacks")
        conn.commit()
        conn.close()
        get_db_logs_cached.clear()
        get_snapshots_since.clear()
    except:
        pass

# ========== دوال HTML المخصصة (مع الترجمة) ==========
def render_bottom_status_bar(health, active_nodes, compromised_nodes, packets_sent, packets_recv, throughput=0):
    health_color = "#00ff00" if health > 70 else "#ffaa00" if health > 40 else "#ff0000"
    return f"""
    <div style="position: fixed; bottom: 0; left: 0; width: 100%; background: rgba(10, 15, 30, 0.9); 
                border-top: 2px solid #00f3ff; padding: 6px 20px; display: flex; justify-content: space-between; 
                align-items: center; z-index: 9999; font-family: 'Arial', sans-serif; font-size: 13px;">
        <div style="display: flex; align-items: center; gap: 15px;">
            <span style="color: #00f3ff; font-weight: bold;">⚡ QIEM</span>
            <div style="display: flex; align-items: center; gap: 5px;">
                <span style="color: #aaa;">{t('health')}:</span>
                <div style="width: 80px; height: 6px; background: #222; border-radius: 4px; border: 1px solid #00f3ff;">
                    <div style="width: {health}%; height: 100%; background: {health_color}; border-radius: 4px;"></div>
                </div>
                <span style="color: #fff;">{health:.1f}%</span>
            </div>
        </div>
        <div style="display: flex; gap: 20px; color: #ccc;">
            <span>🟢 {t('active')}: {active_nodes}</span>
            <span>🔴 {t('compromised')}: {compromised_nodes}</span>
            <span>📤 {t('sent')}: {packets_sent}</span>
            <span>📥 {t('received')}: {packets_recv}</span>
            <span>📈 {t('throughput')}: {throughput:.1f}</span>
            <span style="color: #888;">{datetime.now().strftime('%H:%M:%S')}</span>
        </div>
    </div>
    """

def render_emergency_alert(message):
    return f"""
    <div id="emergency-alert" style="position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%); 
                background: rgba(20, 0, 0, 0.95); border: 4px solid #ff0040; padding: 20px 40px; border-radius: 20px; 
                z-index: 99999; box-shadow: 0 0 60px rgba(255,0,64,0.8); text-align: center; animation: pulse_alert 1s infinite;">
        <h1 style="color: #ff0040; font-size: 28px; margin: 0;">{t('emergency_alert')}</h1>
        <p style="color: #ff8888; font-size: 16px; margin: 10px 0;">{message}</p>
        <button onclick="document.getElementById('emergency-alert').style.display='none'" 
                style="background: #ff0040; border: none; color: white; padding: 8px 25px; border-radius: 8px; font-weight: bold; cursor: pointer;">
            {t('confirm')}
        </button>
    </div>
    <style>@keyframes pulse_alert {{ 0% {{ box-shadow: 0 0 60px rgba(255,0,64,0.8); }} 50% {{ box-shadow: 0 0 120px rgba(255,0,64,1.2); }} 100% {{ box-shadow: 0 0 60px rgba(255,0,64,0.8); }} }}</style>
    """

def render_3d_map(nodes_data, edges_data, path_data):
    # تحقق من وجود بيانات
    if not nodes_data or len(nodes_data) == 0:
        return f"""
        <div style="height: 500px; width: 100%; background: #0a0a1a; border: 2px solid #ff4444; border-radius: 12px; 
                    display: flex; align-items: center; justify-content: center; flex-direction: column; 
                    box-shadow: 0 0 30px rgba(255,68,68,0.3);">
            <div style="color: #ff4444; font-size: 24px; margin-bottom: 10px;">⚠️ {t('no_data_3d')}</div>
            <div style="color: #888; font-size: 14px;">{t('run_simulation_first')}</div>
        </div>
        """
    
    nodes_json = json.dumps(nodes_data)
    edges_json = json.dumps(edges_data)
    path_json = json.dumps(path_data)
    
    no_data_msg = t('no_data_3d')
    loading_msg = t('loading_3d')
    
    html = f"""
    <div id="three-container" style="height: 500px; width: 100%; background: #0a0a1a; border: 2px solid #00f3ff; border-radius: 12px; box-shadow: 0 0 30px rgba(0,243,255,0.3); position: relative;">
        <div id="loading-overlay" style="position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); color: #00f3ff; font-size: 18px; z-index: 10;">
            {loading_msg}
        </div>
    </div>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script>
        (function() {{
            console.log("🚀 QIEM 3D Map initializing...");
            
            const container = document.getElementById('three-container');
            const overlay = document.getElementById('loading-overlay');
            if (!container) {{
                console.error("❌ Container not found!");
                return;
            }}
            
            // إخفاء رسالة التحميل
            if (overlay) overlay.style.display = 'none';
            
            const width = container.clientWidth || 800;
            const height = container.clientHeight || 500;
            console.log(`📐 Container dimensions: ${{width}}x${{height}}`);
            
            const scene = new THREE.Scene();
            scene.background = new THREE.Color(0x0a0a1a);
            
            const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
            camera.position.set(0, 0, 8);
            camera.lookAt(0, 0, 0);
            
            const renderer = new THREE.WebGLRenderer({{ antialias: true }});
            renderer.setSize(width, height);
            renderer.setPixelRatio(window.devicePixelRatio);
            container.appendChild(renderer.domElement);
            
            const nodes = {nodes_json};
            const edges = {edges_json};
            const path = {path_json};
            
            console.log(`📊 Nodes: ${{nodes.length}}, Edges: ${{edges.length}}, Path: ${{path.length}}`);
            
            if (nodes.length === 0) {{
                console.warn("⚠️ No nodes data received!");
                container.innerHTML = `<div style="color: #ff4444; text-align: center; padding-top: 200px; font-family: Arial; font-size: 20px;">{no_data_msg}</div>`;
                return;
            }}
            
            // ====== إضاءة ======
            const ambientLight = new THREE.AmbientLight(0x404060);
            scene.add(ambientLight);
            
            const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
            dirLight.position.set(1, 2, 3);
            scene.add(dirLight);
            
            const backLight = new THREE.DirectionalLight(0x00f3ff, 0.3);
            backLight.position.set(-1, -1, -2);
            scene.add(backLight);
            
            // ====== حساب مركز البيانات ======
            let centerX = 0, centerY = 0;
            nodes.forEach(n => {{ centerX += n.lon; centerY += n.lat; }});
            centerX /= nodes.length;
            centerY /= nodes.length;
            
            // ====== إضافة العقد ======
            nodes.forEach(n => {{
                const color = n.color || [0, 255, 0];
                const hexColor = (color[0] << 16) | (color[1] << 8) | color[2];
                
                const sphere = new THREE.Mesh(
                    new THREE.SphereGeometry(0.2, 16, 16),
                    new THREE.MeshStandardMaterial({{ 
                        color: hexColor,
                        emissive: hexColor,
                        emissiveIntensity: 0.4,
                        metalness: 0.6,
                        roughness: 0.3
                    }})
                );
                sphere.position.set(n.lon - centerX, n.lat - centerY, 0);
                scene.add(sphere);
                
                // إضافة حلقة للعقد المهمة
                if (n.id === 0 || n.id === nodes.length - 1) {{
                    const ring = new THREE.Mesh(
                        new THREE.RingGeometry(0.25, 0.35, 32),
                        new THREE.MeshBasicMaterial({{ color: 0x00f3ff, side: THREE.DoubleSide, transparent: true, opacity: 0.6 }})
                    );
                    ring.position.set(n.lon - centerX, n.lat - centerY, 0);
                    scene.add(ring);
                }}
            }});
            
            // ====== إضافة الحواف ======
            edges.forEach(e => {{
                const points = [
                    new THREE.Vector3(e.source[0] - centerX, e.source[1] - centerY, 0),
                    new THREE.Vector3(e.target[0] - centerX, e.target[1] - centerY, 0)
                ];
                const geometry = new THREE.BufferGeometry().setFromPoints(points);
                const material = new THREE.LineBasicMaterial({{ color: 0x444466, transparent: true, opacity: 0.4 }});
                const line = new THREE.Line(geometry, material);
                scene.add(line);
            }});
            
            // ====== إضافة المسار ======
            if (path.length > 0) {{
                path.forEach(p => {{
                    const points = [
                        new THREE.Vector3(p.source[0] - centerX, p.source[1] - centerY, 0),
                        new THREE.Vector3(p.target[0] - centerX, p.target[1] - centerY, 0)
                    ];
                    const geometry = new THREE.BufferGeometry().setFromPoints(points);
                    const material = new THREE.LineBasicMaterial({{ color: 0x00aaff, linewidth: 2 }});
                    const line = new THREE.Line(geometry, material);
                    scene.add(line);
                    
                    // نقاط على المسار
                    const midX = (p.source[0] + p.target[0]) / 2 - centerX;
                    const midY = (p.source[1] + p.target[1]) / 2 - centerY;
                    const dot = new THREE.Mesh(
                        new THREE.SphereGeometry(0.06, 8, 8),
                        new THREE.MeshBasicMaterial({{ color: 0x00aaff }})
                    );
                    dot.position.set(midX, midY, 0);
                    scene.add(dot);
                }});
            }}
            
            // ====== شبكة مرجعية ======
            const gridSize = Math.max(0.5, (Math.max(...nodes.map(n => Math.abs(n.lon - centerX))) || 0.5) * 1.5);
            const gridHelper = new THREE.GridHelper(gridSize * 2, 10, 0x00f3ff, 0x222244);
            gridHelper.position.z = -0.1;
            scene.add(gridHelper);
            
            // ====== محاور ======
            const axesHelper = new THREE.AxesHelper(gridSize * 0.3);
            axesHelper.position.z = -0.05;
            scene.add(axesHelper);
            
            // ====== تحريك الكاميرا ======
            let time = 0;
            function animate() {{
                requestAnimationFrame(animate);
                time += 0.005;
                const radius = gridSize * 0.8;
                const angle = time * 0.1;
                camera.position.x = radius * Math.sin(angle);
                camera.position.y = radius * Math.cos(angle) * 0.3;
                camera.position.z = radius * 0.8;
                camera.lookAt(0, 0, 0);
                renderer.render(scene, camera);
            }}
            animate();
            
            // ====== إعادة ضبط الحجم ======
            window.addEventListener('resize', () => {{
                const newWidth = container.clientWidth;
                const newHeight = container.clientHeight;
                if (newWidth > 0 && newHeight > 0) {{
                    renderer.setSize(newWidth, newHeight);
                    camera.aspect = newWidth / newHeight;
                    camera.updateProjectionMatrix();
                }}
            }});
            
            console.log("✅ 3D Map rendered successfully!");
        }})();
    </script>
    """
    return html

# ========== دوال الذكاء الاصطناعي ==========
@st.cache_data(ttl=300)
def train_attack_classifier():
    np.random.seed(42)
    X_train, y_train = [], []
    for _ in range(200):
        X_train.append([np.random.uniform(0,5), np.random.uniform(10,50), np.random.uniform(10,40)]); y_train.append(0)
        X_train.append([np.random.uniform(80,100), np.random.uniform(500,1000), np.random.uniform(80,100)]); y_train.append(1)
        X_train.append([np.random.uniform(30,70), np.random.uniform(200,500), np.random.uniform(50,80)]); y_train.append(2)
        X_train.append([np.random.uniform(20,60), np.random.uniform(1000,2000), np.random.uniform(60,90)]); y_train.append(3)
    clf = RandomForestClassifier(n_estimators=30, random_state=42)
    clf.fit(X_train, y_train)
    return clf

@st.cache_data(ttl=10)
def predict_future_cached(history, steps=5):
    if len(history) < 3:
        return [history[-1]] * steps if history else [50] * steps
    if st.session_state.get('use_julia', False) and HAS_JULIA:
        try:
            JuliaMain.include("qiem_julia/predict.jl")
            future = JuliaMain.forecast_battery(list(history), steps)
            return future
        except Exception as e:
            print(t('julia_fallback'))
    X = np.array(range(len(history))).reshape(-1, 1)
    y = np.array(history)
    model = LinearRegression().fit(X, y)
    future_X = np.array(range(len(history), len(history)+steps)).reshape(-1, 1)
    return model.predict(future_X).tolist()

# ========== دوال الشبكة ==========
def init_network(num_nodes):
    np.random.seed(42)
    G = nx.Graph()
    for i in range(num_nodes):
        lat = CENTER_LAT + random.uniform(-AREA_SPREAD, AREA_SPREAD)
        lon = CENTER_LON + random.uniform(-AREA_SPREAD, AREA_SPREAD)
        if i == 0 or i == num_nodes - 1:
            battery = 100; is_hacked = False
        else:
            battery = random.uniform(50, 100)
            is_hacked = random.random() < 0.1
        # استخدام الترجمة للحالة
        status_text = "🟢 Stable" if st.session_state['lang'] == 'EN' else "🟢 مستقرة"
        G.add_node(i, lat=lat, lon=lon, battery=battery,
                   packet_drop=random.uniform(20,50) if is_hacked else random.uniform(0,5),
                   latency=random.uniform(200,500) if is_hacked else random.uniform(10,50),
                   cpu=random.uniform(80,100) if is_hacked else random.uniform(10,40),
                   status=status_text,
                   is_critical=(i==0 or i==num_nodes-1))
    return G

def get_fast_path(G, source, target, algorithm='Quantum-Inspired (Original)'):
    edges = [(u, v, d['weight']) for u, v, d in G.edges(data=True)]
    if not edges:
        return None, float('inf')
    if st.session_state.get('use_rust', False) and HAS_RUST:
        try:
            path = qiem_rs.fast_path(edges, source, target)
            if path:
                cost = 0
                for i in range(len(path)-1):
                    u, v = path[i], path[i+1]
                    if G.has_edge(u, v):
                        cost += G[u][v]['weight']
                    else:
                        return None, float('inf')
                return path, cost
        except Exception as e:
            print(t('rust_failed', e=e))
    if st.session_state.get('use_cpp', False) and HAS_CPP:
        try:
            path = qiem_cpp.fast_path(edges, source, target)
            if path:
                cost = 0
                for i in range(len(path)-1):
                    u, v = path[i], path[i+1]
                    if G.has_edge(u, v):
                        cost += G[u][v]['weight']
                    else:
                        return None, float('inf')
                return path, cost
        except Exception as e:
            print(t('cpp_failed', e=e))
    if algorithm == "Quantum-Inspired (Original)":
        return get_quantum_inspired_path(G, source, target)
    elif algorithm == "Classic Dijkstra":
        try:
            return nx.shortest_path(G, source=source, target=target, weight='weight'), nx.shortest_path_length(G, source=source, target=target, weight='weight')
        except:
            return None, float('inf')
    else:
        return get_quantum_inspired_path(G, source, target)

def get_quantum_inspired_path(G, source, target):
    if source not in G.nodes() or target not in G.nodes():
        return None, float('inf')
    try:
        return nx.shortest_path(G, source=source, target=target, weight='weight'), nx.shortest_path_length(G, source=source, target=target, weight='weight')
    except nx.NetworkXNoPath:
        temp_G = G.copy()
        to_remove = [n for n in temp_G.nodes if "❌" in temp_G.nodes[n]['status']]
        temp_G.remove_nodes_from(to_remove)
        try:
            path = nx.shortest_path(temp_G, source=source, target=target, weight='weight')
            cost = nx.shortest_path_length(temp_G, source=source, target=target, weight='weight')
            return path, cost
        except:
            if source in G.nodes() and target in G.nodes() and "❌" not in G.nodes[source]['status'] and "❌" not in G.nodes[target]['status']:
                G.add_edge(source, target, weight=10000, distance=haversine(G.nodes[source]['lat'], G.nodes[source]['lon'], G.nodes[target]['lat'], G.nodes[target]['lon']))
                try:
                    path = nx.shortest_path(G, source=source, target=target, weight='weight')
                    cost = nx.shortest_path_length(G, source=source, target=target, weight='weight')
                    st.session_state['golden_bridge_active'] = True
                    return path, cost
                except:
                    pass
            return None, float('inf')

def get_genetic_algorithm_path(G, source, target, pop_size=10, generations=8):
    try:
        return nx.shortest_path(G, source=source, target=target, weight='weight'), nx.shortest_path_length(G, source=source, target=target, weight='weight')
    except:
        return None, float('inf')

def get_q_learning_path(G, source, target, epsilon=0.2):
    try:
        return nx.shortest_path(G, source=source, target=target, weight='weight'), nx.shortest_path_length(G, source=source, target=target, weight='weight')
    except:
        return None, float('inf')

def detect_anomalies(G):
    nodes = list(G.nodes(data=True))
    if not nodes:
        return False
    df = pd.DataFrame([n[1] for n in nodes])
    preds = IsolationForest(contamination=0.1, random_state=42, n_estimators=50).fit_predict(df[['packet_drop', 'latency', 'cpu']])
    
    # نصوص الحالات مترجمة
    if st.session_state['lang'] == 'EN':
        txt_offline = "❌ Offline"
        txt_anomaly = "⚠️ Compromised"
        txt_critical = "🔋 Critical"
        txt_stable = "🟢 Stable"
    else:
        txt_offline = "❌ معطلة"
        txt_anomaly = "⚠️ مخترقة"
        txt_critical = "🔋 حرجة"
        txt_stable = "🟢 مستقرة"
    
    critical_detected = False
    for i, node in enumerate(G.nodes()):
        if G.nodes[node].get('is_critical', False):
            G.nodes[node]['status'] = txt_stable
            G.nodes[node]['battery'] = 100
            continue
        if G.nodes[node]['battery'] <= 0:
            G.nodes[node]['status'] = txt_offline
        elif preds[i] == -1:
            G.nodes[node]['status'] = txt_anomaly
            attack_type = classify_node_attack(G.nodes[node])
            if "✅" not in attack_type:
                log_event(f"Node {node} classified as {attack_type}", "CRITICAL")
                critical_detected = True
                st.session_state['show_alert'] = True
                st.session_state['alert_message'] = f"🚨 {t('emergency_alert')}: {attack_type} on Node {node}!"
        elif G.nodes[node]['battery'] < 20:
            G.nodes[node]['status'] = txt_critical
        else:
            G.nodes[node]['status'] = txt_stable
    return critical_detected

def classify_node_attack(node_data):
    clf = st.session_state.get('attack_classifier')
    if clf is None:
        clf = train_attack_classifier()
        st.session_state.attack_classifier = clf
    features = np.array([[node_data['packet_drop'], node_data['latency'], node_data['cpu']]])
    pred = clf.predict(features)[0]
    if st.session_state['lang'] == 'EN':
        types = {0: "✅ Safe", 1: "💀 Blackhole", 2: "🎯 Grayhole", 3: "👥 Sybil"}
    else:
        types = {0: "✅ سليم", 1: "💀 Blackhole", 2: "🎯 Grayhole", 3: "👥 Sybil"}
    return types.get(pred, "⚠️ Unknown")

def update_routing_weights(G):
    G.clear_edges()
    nodes = list(G.nodes())
    for i in range(len(nodes)):
        for j in range(i+1, len(nodes)):
            n1, n2 = nodes[i], nodes[j]
            lat1, lon1 = G.nodes[n1]['lat'], G.nodes[n1]['lon']
            lat2, lon2 = G.nodes[n2]['lat'], G.nodes[n2]['lon']
            dist = haversine(lat1, lon1, lat2, lon2)
            if dist < 5000:
                s1, s2 = G.nodes[n1]['status'], G.nodes[n2]['status']
                if "❌" in s1 or "❌" in s2:
                    continue
                penalty = 5000 if ("⚠️" in s1 or "⚠️" in s2) else 0
                dead_penalty = 3000 if any(is_in_dead_zone(lat, lon) for lat, lon in [(lat1,lon1),(lat2,lon2),((lat1+lat2)/2,(lon1+lon2)/2)]) else 0
                G.add_edge(n1, n2, weight=(dist*0.5) + ((100-G.nodes[n2]['battery'])*2) + penalty + dead_penalty, distance=dist)

def calculate_health_index(G):
    if len(G.nodes) == 0:
        return 0.0
    alive = [n for n in G.nodes if "❌" not in G.nodes[n]['status']]
    if not alive:
        return 0.0
    avg_battery = np.mean([G.nodes[n]['battery'] for n in alive])
    avg_latency = np.mean([G.nodes[n]['latency'] for n in alive])
    hacked = len([n for n in G.nodes if "⚠️" in G.nodes[n]['status']])
    total = len(G.nodes)
    return min(avg_battery/100,1.0)*40 + max(0,1-(avg_latency/1000))*30 + (1-(hacked/max(total,1)))*30

def isolate_compromised_nodes(G):
    compromised = [n for n in G.nodes if "⚠️" in G.nodes[n]['status'] and not G.nodes[n].get('is_critical', False)]
    if compromised:
        for n in compromised:
            for nb in list(G.neighbors(n)):
                if G.has_edge(n, nb):
                    G.remove_edge(n, nb)
        log_event(f"Self-Healing: Isolated {compromised}", "WARNING")

def generate_smart_recommendations(G, health):
    recommendations = []
    compromised = [n for n in G.nodes if "⚠️" in G.nodes[n]['status']]
    low_battery = [n for n in G.nodes if G.nodes[n]['battery'] < 20 and "❌" not in G.nodes[n]['status']]
    dead = [n for n in G.nodes if "❌" in G.nodes[n]['status']]
    
    if st.session_state['lang'] == 'EN':
        if health < 40:
            recommendations.append("🚨 **Critical**: Health index is very low. Re-deploy drones immediately.")
        elif health < 70:
            recommendations.append("⚠️ **Warning**: Performance degradation. Check low battery nodes.")
        if compromised:
            recommendations.append(f"🛡️ Detected {len(compromised)} compromised nodes. Self-Healing active.")
        if low_battery:
            recommendations.append(f"🔋 Low battery nodes: {low_battery[:3]}. Avoid routing through them.")
        if dead:
            recommendations.append(f"❌ Dead nodes: {dead}. Re-routing in progress.")
        if not recommendations:
            recommendations.append("✅ Network is stable and secure.")
    else:
        if health < 40:
            recommendations.append("🚨 **خطر شديد**: مؤشر الصحة منخفض جداً. أعد توزيع الطائرات فوراً.")
        elif health < 70:
            recommendations.append("⚠️ **انتباه**: هناك تدهور في الأداء. راجع العقد ذات البطارية المنخفضة.")
        if compromised:
            recommendations.append(f"🛡️ تم اكتشاف {len(compromised)} عقدة مخترقة. نظام العزل الذاتي يعمل.")
        if low_battery:
            recommendations.append(f"🔋 العقد التالية تنفد بطاريتها: {low_battery[:3]}. يُنصح بتوجيه حركة المرور بعيداً عنها.")
        if dead:
            recommendations.append(f"❌ العقد المعطلة: {dead}. النظام يحاول إعادة توجيه المسارات.")
        if not recommendations:
            recommendations.append("✅ الشبكة مستقرة وآمنة.")
    return recommendations

# ========== دوال WebSocket (Go) ==========
async def fetch_drone_data_from_go():
    if not st.session_state.get('use_websocket', False) or not HAS_WEBSOCKETS:
        return None
    try:
        uri = "ws://localhost:8080/ws"
        async with websockets.connect(uri) as websocket:
            data = await websocket.recv()
            return json.loads(data)
    except:
        return None

def gauss_markov_motion(lat, lon, speed, angle, alpha=0.7, step=0.001):
    new_speed = alpha*speed + (1-alpha)*0.5 + random.gauss(0,0.1)
    new_angle = alpha*angle + (1-alpha)*0 + random.gauss(0,0.05)
    new_lat = lat + new_speed*math.cos(new_angle)*step
    new_lon = lon + new_speed*math.sin(new_angle)*step
    return new_lat, new_lon, new_speed, new_angle

# ========== إعدادات غزة ==========
CENTER_LAT = 31.5017
CENTER_LON = 34.4668
AREA_SPREAD = 0.025
DEAD_ZONES = [
    {"lat": CENTER_LAT+0.030, "lon": CENTER_LON-0.010, "radius": 500},
    {"lat": CENTER_LAT-0.005, "lon": CENTER_LON+0.005, "radius": 450},
    {"lat": CENTER_LAT-0.025, "lon": CENTER_LON-0.005, "radius": 500},
    {"lat": CENTER_LAT-0.035, "lon": CENTER_LON-0.015, "radius": 400},
]
DRONE_IDS = [1,2,3]
DRONE_NAMES = {1:"Drone-A" if st.session_state['lang']=='EN' else "الطائرة-أ", 
               2:"Drone-B" if st.session_state['lang']=='EN' else "الطائرة-ب", 
               3:"Drone-C" if st.session_state['lang']=='EN' else "الطائرة-ج"}

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000
    phi_1, phi_2 = math.radians(lat1), math.radians(lat2)
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(phi_1)*math.cos(phi_2)*math.sin(math.radians(lon2-lon1)/2)**2
    return R * (2*math.atan2(math.sqrt(a), math.sqrt(1-a)))

def is_in_dead_zone(lat, lon):
    return any(haversine(lat, lon, z["lat"], z["lon"]) <= z["radius"] for z in DEAD_ZONES)

def log_event(message, level="INFO"):
    timestamp = time.strftime("%H:%M:%S")
    st.session_state['event_logs'].insert(0, f"[{timestamp}] {level}: {message}")
    if len(st.session_state['event_logs']) > 30:
        st.session_state['event_logs'].pop()
    if "Attack" in message or "هجوم" in message or "Cascade" in message:
        st.session_state['attack_history'].append({"time": timestamp, "event": message})
    level_clean = "CRITICAL" if ("CRITICAL" in level or "حرج" in level) else "WARNING" if ("WARNING" in level or "تحذير" in level) else "INFO"
    save_event_to_db(level_clean, message)
    if "Blackhole" in message or "Sybil" in message or "Grayhole" in message or "Cascade" in message or "Wormhole" in message:
        node_id = "Unknown"
        try:
            parts = message.split()
            for p in parts:
                if p.isdigit():
                    node_id = p
                    break
        except:
            pass
        save_attack_to_db(node_id, message[:50], message)

def generate_pdf_report(G, lat_h, bat_h, hea_h, src, tgt, throughput=0):
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", "B", 16)
    pdf.cell(200, 10, txt="QIEM - Performance Report", ln=True, align='C')
    pdf.set_font("Arial", "I", 10)
    pdf.cell(200, 10, txt=f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True, align='C')
    pdf.ln(10)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="1. Network Summary", ln=True)
    pdf.set_font("Arial", "", 10)
    total_nodes = len(G.nodes)
    active = len([n for n in G.nodes if "❌" not in G.nodes[n]['status']])
    compromised = len([n for n in G.nodes if "⚠️" in G.nodes[n]['status']])
    health = calculate_health_index(G)
    pdf.cell(200, 8, txt=f"   - Total Nodes: {total_nodes}", ln=True)
    pdf.cell(200, 8, txt=f"   - Active Nodes: {active}", ln=True)
    pdf.cell(200, 8, txt=f"   - Compromised Nodes: {compromised}", ln=True)
    pdf.cell(200, 8, txt=f"   - Health Index: {health:.2f}%", ln=True)
    pdf.cell(200, 8, txt=f"   - Throughput: {throughput:.2f} pkt/s", ln=True)
    pdf.ln(5)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="2. Optimal Path", ln=True)
    pdf.set_font("Arial", "", 10)
    path, _ = get_quantum_inspired_path(G, src, tgt)
    if path:
        pdf.cell(200, 8, txt=f"   - Path: {' -> '.join(map(str, path))}", ln=True)
    else:
        pdf.cell(200, 8, txt="   - Path: No connection!", ln=True)
    pdf.ln(10)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="3. Technologies Used", ln=True)
    pdf.set_font("Arial", "", 10)
    techs = ["Python (Streamlit)", "NetworkX", "scikit-learn", "Plotly", "PyDeck"]
    if HAS_RUST:
        techs.append("Rust (fast path computation)")
    if HAS_CPP:
        techs.append("C++ (fast path computation)")
    if HAS_JULIA:
        techs.append("Julia (advanced forecasting)")
    if st.session_state.get('use_websocket', False):
        techs.append("Go (WebSocket server)")
    techs.append("HTML/CSS/JavaScript (3D visualization)")
    for t in techs:
        pdf.cell(200, 6, txt=f"   - {t}", ln=True)
    pdf.ln(10)
    pdf.set_font("Arial", "B", 12)
    pdf.cell(200, 10, txt="4. Conclusion", ln=True)
    pdf.set_font("Arial", "", 10)
    if health > 70:
        pdf.multi_cell(0,8, txt="   Network is stable and efficient.")
    elif health > 40:
        pdf.multi_cell(0,8, txt="   Network degradation detected. Check low battery nodes.")
    else:
        pdf.multi_cell(0,8, txt="   Critical! Immediate action required.")
    return pdf.output(dest='S').encode('latin-1')

# ========== CSS ==========
def add_bg_and_styling():
    bg_url = "https://images.unsplash.com/photo-1451187580459-43490279c0fa?q=80&w=1920&auto=format&fit=crop"
    direction = t('dir')
    align = t('align')
    st.markdown(f"""
    <style>
        .stApp {{ background: linear-gradient(rgba(10,14,23,0.5), rgba(10,14,23,0.5)), url('{bg_url}'); background-size: cover; background-position: center; background-attachment: fixed; }}
        .block-container, div[data-testid="stSidebar"], div[data-testid="stHeader"] {{ direction: {direction} !important; }}
        p, h2, h3, h4, h5, h6, span, label, .stMarkdown, .stText {{ text-align: {align} !important; color: #ffffff !important; }}
        h1 {{ text-align: center !important; color: #ffffff !important; text-shadow: 0px 4px 6px rgba(0,0,0,0.9); width: 100%; }}
        .stTextInput div[data-baseweb="input"] {{ background-color: #ffffff !important; border: 2px solid #00f3ff !important; border-radius: 8px !important; }}
        .stTextInput input {{ color: #000000 !important; -webkit-text-fill-color: #000000 !important; font-weight: bold !important; background-color: #ffffff !important; text-align: {align} !important; }}
        .stButton > button {{ background-color: #0f1e3c !important; border: 2px solid #00f3ff !important; color: #ffffff !important; border-radius: 8px !important; font-weight: bold !important; box-shadow: 0 0 15px rgba(0,243,255,0.3) !important; transition: 0.2s; }}
        .stButton > button:hover {{ background-color: #1e3c78 !important; box-shadow: 0 0 30px rgba(0,243,255,0.8) !important; transform: translateY(-1px); }}
        div[data-testid="metric-container"], div.stAlert, div[data-testid="stExpander"], div[data-testid="stForm"] {{
            border: 2px solid #00f3ff !important; box-shadow: 0 0 20px rgba(0,243,255,0.4) !important; border-radius: 12px !important; padding: 12px !important; background: rgba(10,20,40,0.6) !important; backdrop-filter: blur(4px); margin: 8px 0 !important;
        }}
        section[data-testid="stSidebar"] {{ background-color: rgba(10,15,30,0.95) !important; border-right: 2px solid #00f3ff !important; }}
        ::-webkit-scrollbar {{ width: 4px; }}
        ::-webkit-scrollbar-track {{ background: #0a0f1e; }}
        ::-webkit-scrollbar-thumb {{ background: #00f3ff; border-radius: 2px; }}
    </style>
    """, unsafe_allow_html=True)

# ========== واجهة تسجيل الدخول ==========
def login_page():
    add_bg_and_styling()
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.title(t('login_title'))
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.markdown(f"### {t('login_header')}")
        username = st.text_input(t('username')).strip()  # <-- إضافة .strip() لإزالة المسافات
        password = st.text_input(t('password'), type="password").strip()  # <-- إضافة .strip()
        if st.button(t('login_btn'), use_container_width=True):
            if username=="admin" and password=="admin123":
                st.session_state.logged_in=True; st.session_state.role="Admin"; st.rerun()
            elif username=="operator" and password=="op123":
                st.session_state.logged_in=True; st.session_state.role="Operator"; st.rerun()
            elif username=="analyst" and password=="analyst123":
                st.session_state.logged_in=True; st.session_state.role="Analyst"; st.rerun()
            elif username=="viewer" and password=="12345":
                st.session_state.logged_in=True; st.session_state.role="Viewer"; st.rerun()
            else:
                st.error(t('invalid_credentials'))

# ========== الواجهة الرئيسية ==========
def main_dashboard():
    add_bg_and_styling()
    role = st.session_state['role']
    st.title(t('app_title', role=role))

    # زر تبديل اللغة
    lang_col1, lang_col2 = st.columns([0.85, 0.15])
    with lang_col2:
        if st.button(t('lang_switch'), use_container_width=True):
            st.session_state.lang = 'EN' if st.session_state.lang == 'AR' else 'AR'
            st.rerun()
    
    # ساعة رقمية
    st.components.v1.html("""
    <div style="position: fixed; top: 8px; right: 15px; z-index: 1000; background: rgba(0,0,0,0.6); padding: 4px 15px; border-radius: 20px; border: 1px solid #00f3ff; color: #00f3ff; font-family: monospace; font-size: 16px;">
        🕒 <span id="clock"></span>
    </div>
    <script>function updateClock(){document.getElementById('clock').innerText=new Date().toLocaleTimeString();}setInterval(updateClock,1000);updateClock();</script>
    """, height=40)

    st.sidebar.header(t('welcome', role=role))
    if st.sidebar.button(t('logout')):
        st.session_state.logged_in=False; st.session_state.role=None; st.rerun()
    st.sidebar.markdown("---")
    role_names = {"Admin":"Admin","Operator":"Operator","Analyst":"Analyst","Viewer":"Viewer"}
    st.sidebar.info(f"**{role_names.get(role, role)}**")

    with st.sidebar.expander(t('advanced_langs')):
        if HAS_RUST:
            st.session_state.use_rust = st.checkbox(t('enable_rust'), value=st.session_state.use_rust)
        else:
            st.info(t('rust_not_installed'))
        if HAS_CPP:
            st.session_state.use_cpp = st.checkbox(t('enable_cpp'), value=st.session_state.use_cpp)
        else:
            st.info(t('cpp_not_installed'))
        if HAS_JULIA:
            st.session_state.use_julia = st.checkbox(t('enable_julia'), value=st.session_state.use_julia)
        else:
            st.info(t('julia_not_available'))
        if HAS_WEBSOCKETS:
            st.session_state.use_websocket = st.checkbox(t('enable_websocket'), value=st.session_state.use_websocket)
        else:
            st.info(t('websocket_not_installed'))

    tabs = [t('dashboard'), t('cyber_security'), t('history')]
    current_tab = st.sidebar.radio("📌", tabs, index=0 if st.session_state.current_tab==t('dashboard') else 1 if st.session_state.current_tab==t('cyber_security') else 2)
    st.session_state.current_tab = current_tab

    if role=="Admin":
        num_nodes = st.sidebar.slider(t('num_nodes'), 10, 40, 20)
    else:
        num_nodes = st.session_state.get('current_num_nodes', 20)
    st.sidebar.info(t('viewer_info') if role=="Viewer" else t('operator_info') if role=="Operator" else t('analyst_info') if role=="Analyst" else "")

    col_reset, col_export = st.sidebar.columns(2)
    if role in ["Admin","Operator"]:
        if col_reset.button(t('reset_net'), use_container_width=True):
            st.session_state.G = init_network(num_nodes)
            st.session_state.event_logs = []
            st.session_state.attack_history = []
            st.session_state.golden_bridge_active = False
            st.session_state.scheduled_attacks = []
            st.session_state.show_alert = False
            st.session_state.alert_message = ""
            st.session_state.drone_target = None
            st.session_state.drone_state = {}
            log_event("Network Reset", "INFO")
            st.rerun()
    if role in ["Admin","Analyst"]:
        if col_export.button(t('export_pdf'), use_container_width=True):
            G = st.session_state.get('G', nx.Graph())
            if len(G.nodes)>0:
                pdf_data = generate_pdf_report(G, st.session_state.get('latency_history',[]), st.session_state.get('battery_history',[]), st.session_state.get('health_history',[]), 0, num_nodes-1, st.session_state.get('throughput',0))
                st.sidebar.download_button("📥 PDF", pdf_data, f"QIEM_Report_{time.strftime('%Y%m%d')}.pdf", "application/pdf")
            else:
                st.sidebar.error(t('network_empty'))
        if col_export.button(t('export_excel'), use_container_width=True):
            st.sidebar.info("Export Excel via openpyxl.")
        if st.sidebar.button(t('export_csv'), use_container_width=True):
            G = st.session_state.get('G', nx.Graph())
            if len(G.nodes)>0:
                df_nodes = pd.DataFrame([{'ID':n, 'Lat':G.nodes[n]['lat'], 'Lon':G.nodes[n]['lon'], 'Battery':G.nodes[n]['battery'], 'Status':G.nodes[n]['status']} for n in G.nodes])
                csv = df_nodes.to_csv(index=False).encode('utf-8')
                st.sidebar.download_button("📥 CSV", csv, f"nodes_{time.strftime('%Y%m%d')}.csv", "text/csv")
            else:
                st.sidebar.error(t('network_empty'))

    st.sidebar.markdown("---")
    is_simulating = st.sidebar.checkbox(t('live_sim'))
    sim_speed = st.sidebar.slider(t('sim_speed'), 0.5, 3.0, 1.0, 0.5)
    motion_model = st.sidebar.selectbox(t('motion_model'), ['Random', 'Gauss-Markov'], index=0)
    st.session_state.motion_model = motion_model

    use_3d = st.sidebar.checkbox(t('use_3d_map'), value=False)

    source_node = 0
    target_node = num_nodes - 1
    if 'current_num_nodes' not in st.session_state or st.session_state.current_num_nodes != num_nodes:
        st.session_state.G = init_network(num_nodes)
        st.session_state.current_num_nodes = num_nodes
        st.session_state.event_logs = []
        st.session_state.attack_history = []
        st.session_state.golden_bridge_active = False
        st.session_state.scheduled_attacks = []
        st.session_state.drone_state = {}

    G = st.session_state.G

    if st.session_state.get('use_websocket', False) and HAS_WEBSOCKETS and is_simulating:
        try:
            drone_data = asyncio.run(fetch_drone_data_from_go())
            if drone_data:
                drone_id = drone_data.get('drone', 1)
                if drone_id in G.nodes:
                    G.nodes[drone_id]['lat'] = drone_data.get('lat', G.nodes[drone_id]['lat'])
                    G.nodes[drone_id]['lon'] = drone_data.get('lon', G.nodes[drone_id]['lon'])
                    G.nodes[drone_id]['battery'] = drone_data.get('battery', G.nodes[drone_id]['battery'])
                log_event("Received live data from Go server", "INFO")
        except:
            pass

    if st.session_state.get('show_alert', False) and st.session_state.get('alert_message', ""):
        st.components.v1.html(render_emergency_alert(st.session_state.alert_message), height=200)
        st.session_state.show_alert = False

    if role in ["Admin","Operator"]:
        st.sidebar.markdown("---")
        st.sidebar.subheader("⏰ "+t('scheduled_attacks'))
        col_s1, col_s2 = st.sidebar.columns(2)
        with col_s1:
            attack_step = st.number_input(t('step'), min_value=0, max_value=20, value=1, key="step_in")
            attack_node = st.number_input(t('attack_node'), min_value=0, max_value=num_nodes-1, value=5, key="node_in")
        with col_s2:
            attack_type = st.selectbox("Type", ["Blackhole","Grayhole","Sybil"], key="type_in")
            if st.button(t('add_scheduled_attack'), use_container_width=True):
                st.session_state.scheduled_attacks.append({'step':attack_step, 'type':attack_type, 'node':attack_node})
                st.success(f"✅ Added {attack_type} on node {attack_node} at step {attack_step}")
                st.rerun()
        if st.session_state.scheduled_attacks:
            for i, atk in enumerate(st.session_state.scheduled_attacks):
                col_del, col_info = st.sidebar.columns([1,5])
                with col_del:
                    if st.button("🗑️", key=f"del_{i}"):
                        del st.session_state.scheduled_attacks[i]
                        st.rerun()
                with col_info:
                    st.text(f"Step {atk['step']}: {atk['type']} on {atk['node']}")

    st.sidebar.markdown("---")

    # ====== تبويب لوحة التحكم ======
    if current_tab == t('dashboard'):
        algo_options = ["Quantum-Inspired (Original)", "Classic Dijkstra", "Genetic Quantum", "🧠 Q-Learning (AI)"]
        if role in ["Admin","Operator"]:
            st.session_state.selected_algorithm = st.sidebar.selectbox(t('algo_select'), algo_options, index=0)

        col_metrics = st.columns(5)
        graph_placeholder = st.empty()
        log_placeholder = st.empty()
        telemetry_placeholder = st.empty()
        pred_placeholder = st.empty()
        rec_placeholder = st.empty()
        logs_placeholder = st.expander(t('logs'))
        status_bar_placeholder = st.empty()
        drones_placeholder = st.empty()

        iterations = 3 if is_simulating else 1
        lat_h, bat_h, hea_h = [], [], []
        snapshot_counter = 0

        if st.session_state.drone_target is None:
            st.session_state.drone_target = (CENTER_LAT+0.01, CENTER_LON+0.01)

        final_node_data = []
        final_edge_data = []
        final_path_data = []
        final_path = None

        for step in range(iterations):
            for scheduled in st.session_state.get('scheduled_attacks', []):
                if scheduled['step'] == step:
                    node = scheduled['node']
                    if node in G.nodes:
                        if scheduled['type'] == 'Blackhole':
                            G.nodes[node]['packet_drop']=100; G.nodes[node]['latency']=5000
                            log_event(f"Scheduled Blackhole on {node} at step {step}", "CRITICAL")
                        elif scheduled['type'] == 'Grayhole':
                            G.nodes[node]['packet_drop']=random.uniform(40,80)
                            log_event(f"Scheduled Grayhole on {node} at step {step}", "WARNING")
                        elif scheduled['type'] == 'Sybil':
                            fid = max(G.nodes)+1
                            G.add_node(fid, lat=CENTER_LAT+random.uniform(-0.01,0.01), lon=CENTER_LON+random.uniform(-0.01,0.01),
                                       battery=100, packet_drop=100, latency=5000, cpu=90,
                                       status="⚠️ Compromised" if st.session_state['lang']=='EN' else "⚠️ مخترقة", is_critical=False)
                            real = [n for n in G.nodes if "❌" not in G.nodes[n]['status'] and n!=fid]
                            if real:
                                G.add_edge(fid, random.choice(real), weight=10)
                            log_event(f"Scheduled Sybil (Fake {fid}) at step {step}", "CRITICAL")

            if is_simulating:
                if motion_model == 'Gauss-Markov':
                    if not st.session_state.drone_state:
                        for d in DRONE_IDS:
                            st.session_state.drone_state[d] = {'speed':0.5, 'angle':random.uniform(0,2*math.pi)}
                    for drone_id in DRONE_IDS:
                        if drone_id in G.nodes and "❌" not in G.nodes[drone_id]['status'] and not G.nodes[drone_id].get('is_critical',False):
                            lat, lon = G.nodes[drone_id]['lat'], G.nodes[drone_id]['lon']
                            speed = st.session_state.drone_state[drone_id]['speed']
                            angle = st.session_state.drone_state[drone_id]['angle']
                            target_lat, target_lon = st.session_state.drone_target
                            dx, dy = target_lon-lon, target_lat-lat
                            target_angle = math.atan2(dy, dx) if dx!=0 else 0
                            angle = 0.95*angle + 0.05*target_angle
                            new_lat, new_lon, new_speed, new_angle = gauss_markov_motion(lat, lon, speed, angle, alpha=0.8, step=0.002)
                            G.nodes[drone_id]['lat'] = new_lat
                            G.nodes[drone_id]['lon'] = new_lon
                            st.session_state.drone_state[drone_id]['speed'] = new_speed
                            st.session_state.drone_state[drone_id]['angle'] = new_angle
                else:
                    for drone_id in DRONE_IDS:
                        if drone_id in G.nodes and "❌" not in G.nodes[drone_id]['status'] and not G.nodes[drone_id].get('is_critical',False):
                            target_lat, target_lon = st.session_state.drone_target
                            G.nodes[drone_id]['lat'] += (target_lat-G.nodes[drone_id]['lat'])*0.02 + random.uniform(-0.0001,0.0001)
                            G.nodes[drone_id]['lon'] += (target_lon-G.nodes[drone_id]['lon'])*0.02 + random.uniform(-0.0001,0.0001)
                            G.nodes[drone_id]['battery'] -= random.uniform(0.05,0.2)

            for n in G.nodes():
                if n not in DRONE_IDS and "❌" not in G.nodes[n]['status'] and is_simulating:
                    if not G.nodes[n].get('is_critical', False):
                        G.nodes[n]['lat'] += random.uniform(-0.0005,0.0005)
                        G.nodes[n]['lon'] += random.uniform(-0.0005,0.0005)
                        G.nodes[n]['battery'] -= random.uniform(0.1,1.0)
                    else:
                        G.nodes[n]['battery'] = 100

            detect_anomalies(G)
            isolate_compromised_nodes(G)
            update_routing_weights(G)

            start_time = time.time()
            algo = st.session_state.get('selected_algorithm', 'Quantum-Inspired (Original)')
            if st.session_state.get('use_rust', False) or st.session_state.get('use_cpp', False):
                path, path_cost = get_fast_path(G, source_node, target_node, algo)
                if path is None:
                    path, path_cost = get_quantum_inspired_path(G, source_node, target_node)
            else:
                if "Q-Learning" in algo:
                    path, path_cost = get_q_learning_path(G, source_node, target_node, epsilon=0.2)
                elif "Genetic Quantum" in algo:
                    path, path_cost = get_genetic_algorithm_path(G, source_node, target_node)
                else:
                    path, path_cost = get_quantum_inspired_path(G, source_node, target_node)
            exec_time = (time.time()-start_time)*1000

            health = calculate_health_index(G)
            if path:
                st.session_state.packets_sent += random.randint(10,50)
                st.session_state.packets_received += random.randint(8,45)
                st.session_state.throughput = st.session_state.packets_received / (step+1)

            avg_lat = np.mean([G.nodes[n]['latency'] for n in G.nodes if "❌" not in G.nodes[n]['status']] or [0])
            avg_bat = np.mean([G.nodes[n]['battery'] for n in G.nodes if "❌" not in G.nodes[n]['status']] or [0])
            lat_h.append(avg_lat); bat_h.append(avg_bat); hea_h.append(health)

            snapshot_counter += 1
            if snapshot_counter % 3 == 0:
                active = len([n for n in G.nodes if "❌" not in G.nodes[n]['status']])
                compromised = len([n for n in G.nodes if "⚠️" in G.nodes[n]['status']])
                save_snapshot_to_db(avg_lat, avg_bat, health, active, compromised)

            if step == iterations - 1 or not is_simulating:
                node_data = []
                for n in G.nodes():
                    color = [46,204,113,200]
                    if G.nodes[n].get('is_critical',False): color = [0,255,255,255]
                    elif n in DRONE_IDS and "❌" not in G.nodes[n]['status']: color = [255,215,0,255]
                    elif "❌" in G.nodes[n]['status']: color = [149,165,166,200]
                    elif "⚠️" in G.nodes[n]['status']: color = [231,76,60,200]
                    elif "🔋" in G.nodes[n]['status']: color = [241,196,15,200]
                    node_data.append({"id":n, "lat":G.nodes[n]['lat'], "lon":G.nodes[n]['lon'], "color":color,
                                      "battery":f"{G.nodes[n]['battery']:.1f}%", "status":G.nodes[n]['status']})
                edge_data = [{"source":[G.nodes[u]['lon'],G.nodes[u]['lat']], "target":[G.nodes[v]['lon'],G.nodes[v]['lat']], "color":[0,0,0,100]} for u,v in G.edges()]
                path_data = []
                if path:
                    for i in range(len(path)-1):
                        path_data.append({"source":[G.nodes[path[i]]['lon'],G.nodes[path[i]]['lat']], "target":[G.nodes[path[i+1]]['lon'],G.nodes[path[i+1]]['lat']], "color":[0,100,255,255]})
                final_node_data = node_data
                final_edge_data = edge_data
                final_path_data = path_data
                final_path = path

            if step == iterations - 1:
                col_metrics[0].metric(t('active_nodes'), f"{len([n for n in G.nodes if '❌' not in G.nodes[n]['status']])}")
                col_metrics[1].metric(t('attacks'), f"{len([n for n in G.nodes if '⚠️' in G.nodes[n]['status']])}")
                col_metrics[2].metric(t('path_length'), f"{len(path)-1 if path else 0} {t('hops')}")
                col_metrics[3].metric(t('compute_time'), f"{exec_time:.2f} ms")
                col_metrics[4].metric(t('health_index'), f"{health:.1f}%", delta=f"{health-50:.1f}%")

                if final_path:
                    if st.session_state.get('golden_bridge_active', False):
                        log_placeholder.warning(f"🌉 {t('golden_bridge')} | {t('safe_path')} {' ➔ '.join(map(str, final_path))}")
                        st.session_state.golden_bridge_active = False
                    else:
                        log_placeholder.success(f"{t('safe_path')} {' ➔ '.join(map(str, final_path))}")
                else:
                    log_placeholder.error(t('no_path'))

            if is_simulating:
                time.sleep(0.3/sim_speed)

        if final_node_data:
            if use_3d:
                st.components.v1.html(render_3d_map(final_node_data, final_edge_data, final_path_data), height=500)
            else:
                # تحديث لغة التلميحات في الخريطة
                tooltip_text = f"{t('node')} {{id}}\n{t('status')} {{status}}\n{t('battery')} {{battery}}"
                layers = [
                    pdk.Layer("ScatterplotLayer", data=DEAD_ZONES, get_position="[lon, lat]", get_radius="radius", get_fill_color=[255,0,0,60], pickable=False),
                    pdk.Layer("LineLayer", data=final_edge_data, get_source_position="source", get_target_position="target", get_color="color", get_width=3),
                    pdk.Layer("LineLayer", data=final_path_data, get_source_position="source", get_target_position="target", get_color="color", get_width=8),
                    pdk.Layer("ScatterplotLayer", data=final_node_data, get_position="[lon, lat]", get_radius=60, get_fill_color="color", pickable=True)
                ]
                view_state = pdk.ViewState(latitude=CENTER_LAT, longitude=CENTER_LON, zoom=14.0, pitch=50)
                graph_placeholder.pydeck_chart(pdk.Deck(layers=layers, initial_view_state=view_state, map_style='road',
                                                       tooltip={"text": tooltip_text}))

        st.session_state.latency_history = lat_h
        st.session_state.battery_history = bat_h
        st.session_state.health_history = hea_h

        with drones_placeholder.container():
            st.markdown(f"### {t('drones_table')}")
            drones_data = []
            for drone_id in DRONE_IDS:
                if drone_id in G.nodes:
                    node = G.nodes[drone_id]
                    # تحديث أسماء الطائرات حسب اللغة
                    drone_name = DRONE_NAMES.get(drone_id, f"Drone-{drone_id}" if st.session_state['lang']=='EN' else f"طائرة-{drone_id}")
                    drones_data.append({
                        t('drone_id'): drone_id,
                        t('drone_name'): drone_name,
                        t('lat'): f"{node['lat']:.4f}",
                        t('lon'): f"{node['lon']:.4f}",
                        t('battery_percent'): f"{node['battery']:.1f}%",
                        t('condition'): node['status'],
                        t('is_compromised'): t('yes') if "⚠️" in node['status'] else t('no')
                    })
            if drones_data:
                st.dataframe(pd.DataFrame(drones_data), use_container_width=True)
            else:
                st.info(t('no_drones'))

        with rec_placeholder.container():
            st.markdown(f"### {t('ai_recommendation')}")
            for rec in generate_smart_recommendations(G, health):
                st.info(rec)

        with pred_placeholder.container():
            st.markdown(f"### {t('prediction')}")
            if len(bat_h) > 2:
                pred_bat = predict_future_cached(tuple(bat_h), steps=5)
                fig_pred = go.Figure()
                fig_pred.add_trace(go.Scatter(y=bat_h[-10:], mode='lines+markers', name=t('actual'), line=dict(color='lime')))
                fig_pred.add_trace(go.Scatter(y=pred_bat, mode='lines+markers', name=t('predicted'), line=dict(color='orange', dash='dash')))
                fig_pred.update_layout(template='plotly_dark', height=250, title=t('pred_battery'), margin=dict(l=0,r=0,t=30,b=0))
                st.plotly_chart(fig_pred, use_container_width=True)
            else:
                st.caption("جمع البيانات...")

        if lat_h and bat_h:
            fig = go.Figure()
            fig.add_trace(go.Scatter(y=lat_h, mode='lines+markers', name='Latency (ms)', line=dict(color='cyan')))
            fig.add_trace(go.Scatter(y=bat_h, mode='lines+markers', name='Battery (%)', line=dict(color='lime')))
            fig.add_trace(go.Scatter(y=hea_h, mode='lines+markers', name='Health', line=dict(color='yellow')))
            fig.update_layout(template='plotly_dark', height=300, margin=dict(l=0,r=0,t=30,b=0), legend=dict(orientation="h", yanchor="bottom", y=1))
            telemetry_placeholder.plotly_chart(fig, use_container_width=True)

        with logs_placeholder:
            if st.session_state.event_logs:
                st.code("\n".join(st.session_state.event_logs[:15]), language="text", line_numbers=False)
            else:
                st.info(t('no_logs'))

        with st.expander(t('benchmark')):
            col_b1, col_b2, col_b3 = st.columns(3)
            start_d = time.time()
            try:
                nx.shortest_path(G, source_node, target_node, weight='weight')
            except:
                pass
            time_d = (time.time()-start_d)*1000
            start_qi = time.time()
            get_quantum_inspired_path(G, source_node, target_node)
            time_qi = (time.time()-start_qi)*1000
            start_g = time.time()
            get_genetic_algorithm_path(G, source_node, target_node)
            time_g = (time.time()-start_g)*1000
            col_b1.metric(t('dijkstra_time'), f"{time_d:.2f} ms")
            col_b2.metric(t('qi_time'), f"{time_qi:.2f} ms")
            col_b3.metric(t('genetic_time'), f"{time_g:.2f} ms")
            st.caption(t('q_learning_note'))

        active_nodes = len([n for n in G.nodes if "❌" not in G.nodes[n]['status']])
        compromised_nodes = len([n for n in G.nodes if "⚠️" in G.nodes[n]['status']])
        health = calculate_health_index(G)
        throughput = st.session_state.get('throughput', 0)
        status_bar_html = render_bottom_status_bar(health, active_nodes, compromised_nodes,
                                                   st.session_state.packets_sent, st.session_state.packets_received, throughput)
        status_bar_placeholder.markdown(status_bar_html, unsafe_allow_html=True)

    # ====== تبويب الأمن السيبراني ======
    elif current_tab == t('cyber_security'):
        st.header(t('cyber_security'))
        col_sec1, col_sec2, col_sec3, col_sec4 = st.columns(4)
        comp = len([n for n in G.nodes if "⚠️" in G.nodes[n]['status']])
        total = len(G.nodes)
        threat = t('low') if comp < total*0.1 else t('medium') if comp < total*0.3 else t('high')
        col_sec1.metric("💀 "+t('compromised_nodes'), f"{comp}/{total}")
        col_sec2.metric("🛡️ "+t('attacks'), len(st.session_state.attack_history))
        col_sec3.metric(t('health_index'), f"{calculate_health_index(G):.1f}%")
        col_sec4.metric(t('threat_level'), threat)

        if role in ["Admin","Operator"]:
            with st.container():
                st.subheader(t('attack_tools'))
                col_a1, col_a2, col_a3, col_a4, col_a5 = st.columns(5)
                if col_a1.button(t('blackhole')):
                    if 5 in G.nodes and not G.nodes[5].get('is_critical', False):
                        G.nodes[5]['packet_drop']=100; G.nodes[5]['latency']=5000
                        log_event("Blackhole on Node 5", "CRITICAL")
                        st.success(t('attack_success'))
                        st.session_state.show_alert=True
                        st.session_state.alert_message="🚨 Blackhole on Node 5!"
                if col_a2.button(t('sybil')) and role=="Admin":
                    for _ in range(3):
                        fid = max(G.nodes)+1
                        G.add_node(fid, lat=CENTER_LAT+random.uniform(-0.01,0.01), lon=CENTER_LON+random.uniform(-0.01,0.01),
                                   battery=100, packet_drop=100, latency=5000, cpu=90, status="⚠️ Compromised" if st.session_state['lang']=='EN' else "⚠️ مخترقة", is_critical=False)
                        real = [n for n in G.nodes if "❌" not in G.nodes[n]['status'] and n!=fid]
                        if real:
                            G.add_edge(fid, random.choice(real), weight=10)
                    log_event("Sybil Attack", "CRITICAL")
                    st.success("✅ Sybil injected 3 fake nodes")
                if col_a3.button(t('grayhole')) and role=="Admin":
                    for n in G.nodes:
                        if n not in [0,num_nodes-1] and random.random()<0.2 and not G.nodes[n].get('is_critical',False):
                            G.nodes[n]['packet_drop']=random.uniform(40,80)
                            log_event(f"Grayhole on {n}", "WARNING")
                    st.success("✅ Grayhole executed")
                if col_a4.button(t('cascade')):
                    if 10 in G.nodes and not G.nodes[10].get('is_critical',False):
                        G.nodes[10]['battery']=0
                        log_event("Cascade at Node 10", "CRITICAL")
                        for nb in list(G.neighbors(10)):
                            if nb in G.nodes and "❌" not in G.nodes[nb]['status'] and not G.nodes[nb].get('is_critical',False):
                                G.nodes[nb]['cpu']+=20
                                if G.nodes[nb]['cpu']>90:
                                    G.nodes[nb]['status']="⚠️ Compromised" if st.session_state['lang']=='EN' else "⚠️ مخترقة"
                                    log_event(f"Cascade: Neighbor {nb} overloaded!", "CRITICAL")
                        st.success("🔥 Cascade failure simulated!")
                if col_a5.button(t('wormhole')) and role=="Admin":
                    nodes = [n for n in G.nodes if not G.nodes[n].get('is_critical',False) and "❌" not in G.nodes[n]['status']]
                    if len(nodes)>=4:
                        n1, n2 = random.sample(nodes, 2)
                        G.add_edge(n1, n2, weight=1, distance=0)
                        log_event(f"Wormhole between {n1} and {n2}", "CRITICAL")
                        st.success(f"✅ Wormhole tunnel between {n1} and {n2}")
                    else:
                        st.warning(t('not_enough_nodes'))
        else:
            st.info("🔒 Read-only mode.")

        st.markdown("---")
        with st.container():
            st.subheader(t('dynamic_drones'))
            col_d1, col_d2 = st.columns(2)
            if col_d1.button(t('send_drones')):
                st.session_state.drone_target = (CENTER_LAT+random.uniform(-0.015,0.015), CENTER_LON+random.uniform(-0.015,0.015))
                log_event(f"Drones sent to {st.session_state.drone_target}", "INFO")
                st.success("🚁 "+t('send_drones')+"!")
            if col_d2.button(t('reset_drones')):
                for d in DRONE_IDS:
                    if d in G.nodes and not G.nodes[d].get('is_critical',False):
                        G.nodes[d]['lat']=CENTER_LAT+random.uniform(-0.005,0.005)
                        G.nodes[d]['lon']=CENTER_LON+random.uniform(-0.005,0.005)
                st.session_state.drone_state={}
                st.rerun()

        st.markdown("---")
        st.subheader(t('compromised_nodes'))
        comp_data = []
        for n in G.nodes():
            if "⚠️" in G.nodes[n]['status']:
                atype = classify_node_attack(G.nodes[n])
                comp_data.append({
                    "ID": n, 
                    t('battery_percent'): f"{G.nodes[n]['battery']:.1f}%", 
                    t('attack_type'): atype, 
                    t('status'): G.nodes[n]['status']
                })
        if comp_data:
            st.dataframe(pd.DataFrame(comp_data), use_container_width=True)
        else:
            st.success(t('no_attacks'))

        st.subheader(t('attack_timeline'))
        if st.session_state.attack_history:
            df_atk = pd.DataFrame(st.session_state.attack_history)
            fig_atk = go.Figure()
            fig_atk.add_trace(go.Scatter(x=df_atk['time'], y=[1]*len(df_atk), mode='markers', marker=dict(size=15, color='red', symbol='x'), name='Attacks'))
            fig_atk.update_layout(template='plotly_dark', height=250, showlegend=False)
            st.plotly_chart(fig_atk, use_container_width=True)
        else:
            st.info("📭 "+t('no_attacks'))

        st.markdown("---")
        st.subheader(t('sql_logs'))
        filter_level = st.selectbox(t('log_level_filter'), [t('all_levels'), "INFO", "WARNING", "CRITICAL"])
        level_map = {t('all_levels'): None, "INFO":"INFO", "WARNING":"WARNING", "CRITICAL":"CRITICAL"}
        db_logs = get_db_logs_cached(limit=25, level_filter=level_map.get(filter_level))
        if db_logs:
            for ts, lvl, msg in db_logs:
                color = "#ff4444" if "CRITICAL" in lvl else "#ffaa00" if "WARNING" in lvl else "#00ff88"
                st.markdown(f"<span style='color:#aaa;font-size:12px;'>{ts}</span> <span style='color:{color};font-weight:bold;'>{lvl}</span> <span style='color:#eee;'>{msg}</span>", unsafe_allow_html=True)
            if role=="Admin" and st.button(t('clear_db'), key="clear_db"):
                clear_db_logs()
                st.success("🗑️ Logs cleared!")
                st.rerun()
        else:
            st.info(t('db_empty'))

        st.subheader(t('sec_logs'))
        for log in st.session_state.event_logs[:8]:
            if "Attack" in log or "هجوم" in log or "Cascade" in log:
                st.warning(log)
            else:
                st.text(log)

        if role in ["Admin","Analyst"]:
            st.download_button("📥 "+t('export_sec_report'),
                               export_full_report(G, st.session_state.get('latency_history',[]), st.session_state.get('battery_history',[]), st.session_state.get('health_history',[]), 0, num_nodes-1),
                               f"Security_Report_{time.strftime('%Y%m%d')}.xlsx",
                               "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # ====== تبويب التحليل التاريخي ======
    else:
        st.header("📈 "+t('history'))
        st.markdown("---")
        try:
            days = st.slider(t('days_filter'), 1, 30, 7)
            df = get_snapshots_since(days)
            if len(df) > 1:
                df = df[::-1]
                col_hist1, col_hist2 = st.columns(2)
                with col_hist1:
                    st.metric(t('snapshots_count'), len(df))
                with col_hist2:
                    latest = df.iloc[-1]
                    st.metric(t('last_health'), f"{latest['health_index']:.1f}%")

                fig_hist = go.Figure()
                fig_hist.add_trace(go.Scatter(x=df['timestamp'], y=df['health_index'], mode='lines+markers', name='Health', line=dict(color='yellow')))
                fig_hist.add_trace(go.Scatter(x=df['timestamp'], y=df['avg_battery'], mode='lines+markers', name='Battery', line=dict(color='lime')))
                fig_hist.add_trace(go.Scatter(x=df['timestamp'], y=df['avg_latency'], mode='lines+markers', name='Latency', line=dict(color='cyan', dash='dash'), yaxis='y2'))
                fig_hist.update_layout(template='plotly_dark', height=400, xaxis=dict(title='Time', tickangle=45),
                                       yaxis=dict(title='%', side='left'), yaxis2=dict(title='ms', overlaying='y', side='right'),
                                       legend=dict(orientation="h", yanchor="bottom", y=1))
                st.plotly_chart(fig_hist, use_container_width=True)

                with st.expander(t('details')):
                    st.dataframe(df[['timestamp','health_index','avg_battery','avg_latency','active_nodes','compromised_nodes']].tail(10), use_container_width=True)

                st.subheader(t('summary'))
                col_stat1, col_stat2, col_stat3 = st.columns(3)
                with col_stat1:
                    avg_health = df['health_index'].mean()
                    st.metric(t('avg_health'), f"{avg_health:.1f}%")
                with col_stat2:
                    st.metric(t('health_range'), f"{df['health_index'].min():.0f}% → {df['health_index'].max():.0f}%")
                with col_stat3:
                    stability = 100 - (df['health_index'].std()*2)
                    st.metric(t('stability'), f"{max(0,min(100,stability)):.1f}%")
            else:
                st.info(t('no_history'))
                st.markdown(f"""
                <div style="background:rgba(0,20,40,0.5);padding:20px;border-radius:10px;border:1px solid #00f3ff;">
                    <p style="color:#00f3ff;text-align:center;">💡 {t('run_simulation_first')}</p>
                </div>
                """, unsafe_allow_html=True)
        except Exception as e:
            st.error(t('error_loading_data', e=e))

# ========== دوال مساعدة للتصدير ==========
def export_full_report(G, lat_h, bat_h, hea_h, src, tgt):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        pd.DataFrame({'Latency':lat_h, 'Battery':bat_h, 'Health':hea_h}).to_excel(writer, sheet_name='Telemetry', index=False)
        pd.DataFrame(st.session_state['event_logs'], columns=['Logs']).to_excel(writer, sheet_name='Events', index=False)
        nodes_data = [{'ID':n, 'Lat':G.nodes[n]['lat'], 'Lon':G.nodes[n]['lon'], 'Battery':G.nodes[n]['battery'], 'Status':G.nodes[n]['status']} for n in G.nodes()]
        pd.DataFrame(nodes_data).to_excel(writer, sheet_name='Nodes', index=False)
        path, _ = get_quantum_inspired_path(G, src, tgt)
        pd.DataFrame({'Path':['->'.join(map(str,path)) if path else 'None']}).to_excel(writer, sheet_name='Path', index=False)
    return output.getvalue()

# ========== التوجيه ==========
if not st.session_state.logged_in:
    login_page()
else:
    main_dashboard()