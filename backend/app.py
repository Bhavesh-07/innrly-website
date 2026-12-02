import os
import time
import html
import shutil
import smtplib
import hashlib
import hmac
import secrets
import base64
import json
from pathlib import Path
import re
from collections import defaultdict
import dns.resolver
import urllib.request
import urllib.parse

# Load .env if present
env_file = Path(__file__).parent / ".env"
if env_file.exists():
    with open(env_file, "r", encoding="utf-8") as f:
        for line in f:
            line_s = line.strip()
            if line_s and not line_s.startswith("#") and "=" in line_s:
                k, v = line_s.split("=", 1)
                os.environ[k.strip()] = v.strip()

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime, timedelta
from typing import Optional, List, Union, Tuple
from fastapi import FastAPI, HTTPException, Request, Response, Depends, File, UploadFile, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
import mysql.connector
from mysql.connector import Error

app = FastAPI(title="Innrly Lead Capture Backend")

# Ensure uploads directory exists and mount it
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Admin Auth Configurations
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "QhotelHub")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "!nnrly#2@27")
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "innrly-secret-admin-session-token-2026")
JWT_SECRET = os.environ.get("JWT_SECRET", "innrly-jwt-secret-key-2026-secure-auth-v1")

security = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return f"pbkdf2_sha256$100000${salt}${key.hex()}"

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        parts = stored_hash.split('$')
        if len(parts) != 4 or parts[0] != 'pbkdf2_sha256':
            return password == stored_hash
        iterations = int(parts[1])
        salt = parts[2]
        key = parts[3]
        new_key = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), iterations)
        return hmac.compare_digest(new_key.hex(), key)
    except Exception:
        return False

def create_access_token(user_id: int, username: str, role: str, permissions: list, name: str = "") -> str:
    payload = {
        "user_id": user_id,
        "username": username,
        "role": role,
        "permissions": permissions,
        "name": name or username,
        "exp": int(time.time()) + (86400 * 7)  # 7 days validity
    }
    payload_bytes = json.dumps(payload, separators=(',', ':')).encode('utf-8')
    payload_b64 = base64.urlsafe_b64encode(payload_bytes).decode('utf-8').rstrip('=')
    sig = hmac.new(JWT_SECRET.encode('utf-8'), payload_b64.encode('utf-8'), hashlib.sha256).digest()
    sig_b64 = base64.urlsafe_b64encode(sig).decode('utf-8').rstrip('=')
    return f"{payload_b64}.{sig_b64}"

def decode_access_token(token: str) -> Optional[dict]:
    # Support static legacy token for backward compatibility
    if token == ADMIN_TOKEN:
        return {
            "user_id": 0,
            "username": ADMIN_USERNAME,
            "name": "Super Administrator",
            "role": "super_admin",
            "permissions": ["all"],
            "exp": int(time.time()) + 86400
        }
    try:
        parts = token.split('.')
        if len(parts) != 2:
            return None
        payload_b64, sig_b64 = parts
        expected_sig = hmac.new(JWT_SECRET.encode('utf-8'), payload_b64.encode('utf-8'), hashlib.sha256).digest()
        sig_padding = '=' * (-len(sig_b64) % 4)
        actual_sig = base64.urlsafe_b64decode(sig_b64 + sig_padding)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        
        payload_padding = '=' * (-len(payload_b64) % 4)
        payload_bytes = base64.urlsafe_b64decode(payload_b64 + payload_padding)
        payload = json.loads(payload_bytes.decode('utf-8'))
        
        if payload.get("exp") and payload["exp"] < time.time():
            return None
        return payload
    except Exception:
        return None

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> dict:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired admin session token")
    return payload

def verify_token(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    user = get_current_user(credentials)
    return user.get("username", "admin")

def require_super_admin(current_user: dict = Depends(get_current_user)) -> dict:
    if current_user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Super Admin privileges required")
    return current_user

def require_permission(module_name: str):
    def dependency(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user.get("role") == "super_admin":
            return current_user
        perms = current_user.get("permissions", [])
        if "all" in perms or module_name in perms:
            return current_user
        raise HTTPException(status_code=403, detail=f"Permission denied for module: {module_name}")
    return dependency

import db_config

_cached_db_config = None

def get_db_connection():
    global _cached_db_config
    
    # Fast-path: use cached working configuration
    if _cached_db_config:
        try:
            conn = mysql.connector.connect(**_cached_db_config)
            if conn.is_connected():
                return conn
        except Error:
            _cached_db_config = None

    # Candidate configs to try in priority order:
    candidate_configs = []

    # 1. Primary DB_CONFIG from .env / .env.local
    primary = dict(db_config.DB_CONFIG)
    candidate_configs.append(primary)
    alt_port = 3307 if primary.get("port") == 3306 else 3306
    candidate_configs.append({**primary, "port": alt_port})

    # 2. Live production credentials (user: bhavik / pass: 33jain33)
    for p in [3306, 3307]:
        candidate_configs.append({
            "host": primary.get("host", "127.0.0.1"),
            "user": "bhavik",
            "password": "33jain33",
            "database": primary.get("database", "innrly_leads"),
            "port": p,
            "connection_timeout": 3
        })

    # 3. Local WAMP / XAMPP development credentials (user: root / pass: empty)
    for p in [3306, 3307]:
        candidate_configs.append({
            "host": primary.get("host", "127.0.0.1"),
            "user": "root",
            "password": "",
            "database": primary.get("database", "innrly_leads"),
            "port": p,
            "connection_timeout": 3
        })

    # 4. Local MySQL root with standard default passwords
    for p in [3306, 3307]:
        for pwd in ["root", "admin", "password", "123456"]:
            candidate_configs.append({
                "host": primary.get("host", "127.0.0.1"),
                "user": "root",
                "password": pwd,
                "database": primary.get("database", "innrly_leads"),
                "port": p,
                "connection_timeout": 3
            })

    # Try each candidate configuration
    last_error = None
    for cfg in candidate_configs:
        try:
            conn = mysql.connector.connect(**cfg)
            if conn.is_connected():
                _cached_db_config = cfg
                return conn
        except Error as e:
            last_error = e
            continue

    print(f"Error connecting to MySQL with candidate configurations. Last error: {last_error}")
    raise HTTPException(status_code=500, detail=f"Database connection error: {last_error}")



def init_db():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # 1. Admin Users Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS admin_users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                username VARCHAR(100) NOT NULL UNIQUE,
                email VARCHAR(255) NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL DEFAULT 'normal_user',
                permissions TEXT NULL,
                status VARCHAR(50) NOT NULL DEFAULT 'active',
                last_login_at DATETIME NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        # 2. Site Settings Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key VARCHAR(191) PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        # 3. SEO Settings Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS seo_settings (
                page_path VARCHAR(255) PRIMARY KEY,
                title VARCHAR(255) NULL,
                description TEXT NULL,
                keywords TEXT NULL,
                og_title VARCHAR(255) NULL,
                og_description TEXT NULL,
                og_image VARCHAR(500) NULL,
                in_sitemap TINYINT(1) DEFAULT 1,
                changefreq VARCHAR(50) DEFAULT 'monthly',
                priority VARCHAR(20) DEFAULT '0.8',
                canonical_url VARCHAR(500) NULL,
                robots_meta VARCHAR(100) DEFAULT 'index, follow',
                structured_data MEDIUMTEXT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        # 4. Lead Rate Limits Table (Shared across all worker processes)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lead_rate_limits (
                id INT AUTO_INCREMENT PRIMARY KEY,
                ip_address VARCHAR(100) NOT NULL,
                requested_at DATETIME NOT NULL,
                INDEX idx_ip_time (ip_address, requested_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        # 5. Lead Event Logs Table
        cur.execute("""
            CREATE TABLE IF NOT EXISTS lead_event_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                log_id VARCHAR(100) NOT NULL UNIQUE,
                source VARCHAR(50) NOT NULL,
                submitter_name VARCHAR(255) NULL,
                submitter_email VARCHAR(255) NULL,
                company_name VARCHAR(255) NULL,
                overall_status VARCHAR(50) NOT NULL,
                db_status VARCHAR(50) NOT NULL,
                db_details LONGTEXT NULL,
                email_status VARCHAR(50) NOT NULL,
                email_error TEXT NULL,
                raw_payload LONGTEXT NULL,
                is_recovered TINYINT(1) DEFAULT 0,
                recovered_at DATETIME NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_log_id (log_id),
                INDEX idx_status (overall_status),
                INDEX idx_created (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        # Ensure contact_leads and trial_leads columns allow safe defaults
        try:
            cur.execute("ALTER TABLE contact_leads MODIFY COLUMN company VARCHAR(255) NULL DEFAULT 'N/A'")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE contact_leads MODIFY COLUMN phone VARCHAR(50) NULL DEFAULT 'N/A'")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE trial_leads MODIFY COLUMN company VARCHAR(255) NULL DEFAULT 'N/A'")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE trial_leads MODIFY COLUMN phone VARCHAR(50) NULL DEFAULT 'N/A'")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE trial_leads MODIFY COLUMN properties VARCHAR(50) NULL DEFAULT ''")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE trial_leads MODIFY COLUMN role VARCHAR(255) NULL DEFAULT ''")
        except Exception:
            pass
        try:
            cur.execute("ALTER TABLE trial_leads MODIFY COLUMN pms VARCHAR(255) NULL DEFAULT ''")
        except Exception:
            pass

        # Check and seed default root admin user
        cur.execute("SELECT id FROM admin_users WHERE username = %s", (ADMIN_USERNAME,))
        if not cur.fetchone():
            default_hash = hash_password(ADMIN_PASSWORD)
            cur.execute("""
                INSERT INTO admin_users (name, username, email, password_hash, role, permissions, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, ("Super Administrator", ADMIN_USERNAME, "admin@innrly.com", default_hash, "super_admin", json.dumps(["all"]), "active"))
            conn.commit()

        # Ensure phone column exists in newsletter_subscribers
        try:
            cur.execute("ALTER TABLE newsletter_subscribers ADD COLUMN phone VARCHAR(50) DEFAULT NULL AFTER email")
            conn.commit()
        except Exception:
            pass

        # Clean up requested test submissions from database
        try:
            cur.execute("DELETE FROM contact_leads WHERE email IN ('x@x.com', 'live.test@hilton.com')")
            cur.execute("DELETE FROM trial_leads WHERE email IN ('x@x.com', 'live.test@hilton.com')")
            cur.execute("DELETE FROM newsletter_subscribers WHERE email IN ('x@x.com', 'live.test@hilton.com')")
            cur.execute("DELETE FROM lead_event_logs WHERE submitter_email IN ('x@x.com', 'live.test@hilton.com')")
            cur.execute("DELETE FROM onboarding_companies WHERE email IN ('x@x.com', 'live.test@hilton.com')")
            conn.commit()
        except Exception:
            pass

        conn.commit()
        cur.close()
        conn.close()
        print("[DB Init] All database tables verified & initialized successfully.")
    except Exception as e:
        print(f"[DB Init] Note: DB startup verification: {e}")

@app.on_event("startup")
async def on_startup():
    init_db()

# Rate limiting storage (in-memory fallback)
LEAD_RATE_LIMITS = defaultdict(list)  # client_ip -> list of timestamps

def check_and_increment_rate_limit(client_ip: str, max_requests: int = 5, window_seconds: int = 60) -> bool:
    """
    Cluster & Multi-worker safe Rate Limiter.
    Persists and aggregates request counts in MySQL `lead_rate_limits` table
    with an in-memory fallback, ensuring strict 5/min limit across all processes.
    Returns: True if request is within rate limit, False if exceeded.
    """
    now = time.time()
    # 1. In-memory check
    LEAD_RATE_LIMITS[client_ip] = [t for t in LEAD_RATE_LIMITS[client_ip] if now - t < window_seconds]
    if len(LEAD_RATE_LIMITS[client_ip]) >= max_requests:
        return False

    # 2. Database shared check across all workers
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cutoff_dt = datetime.utcnow() - timedelta(seconds=window_seconds)
        
        # Cleanup old entries
        cur.execute("DELETE FROM lead_rate_limits WHERE requested_at < %s", (cutoff_dt,))
        
        # Count requests in window
        cur.execute(
            "SELECT COUNT(*) as cnt FROM lead_rate_limits WHERE ip_address = %s AND requested_at >= %s",
            (client_ip, cutoff_dt)
        )
        res = cur.fetchone()
        cnt = res["cnt"] if res else 0
        if cnt >= max_requests:
            cur.close()
            conn.close()
            return False
            
        cur.execute(
            "INSERT INTO lead_rate_limits (ip_address, requested_at) VALUES (%s, %s)",
            (client_ip, datetime.utcnow())
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[RateLimiter] Database rate limit warning: {e}")

    LEAD_RATE_LIMITS[client_ip].append(now)
    return True

# Curated list of known disposable / temporary / typo email domains
DISPOSABLE_EMAIL_DOMAINS = {
    # Common Typo Domains
    "gmial.com", "gmaill.com", "gamil.com", "gmal.com", "gmai.com",
    "hotmial.com", "outlokk.com", "outlok.com", "yaho.com", "yahooo.com", "yhoo.com",

    # Popular Disposable Email Providers
    "10minutemail.com", "10minutemail.net", "10minutemail.org", "10minmail.com", "10minemail.com",
    "20minutemail.com", "anonbox.net", "antichef.com", "armyspy.com", "brefmail.com",
    "burnermail.io", "byom.de", "chacuo.net", "crazymailing.com", "cuvox.de",
    "dayrep.com", "deadaddress.com", "disbox.net", "disbox.org", "discard.email",
    "discardmail.com", "disposable.net", "disposablemail.com", "dispostable.com", "dropmail.me",
    "drdrb.com", "e4ward.com", "einrot.com", "emailondeck.com", "emailtemporanea.com",
    "emailtemporaneo.com", "emailtemporar.ro", "emailtemporario.com.br", "fakemail.net", "fakeinbox.com",
    "fakemailgenerator.com", "fleckens.hu", "fmail.com", "fmail.net", "freenet.de",
    "generator.email", "getairmail.com", "getnada.com", "grr.la", "guerrillamail.biz",
    "guerrillamail.com", "guerrillamail.de", "guerrillamail.net", "guerrillamail.org", "guerrillamailblock.com",
    "gustr.com", "harakirimail.com", "hideaddress.com", "hidemyemail.com", "inboxbear.com",
    "inboxclean.com", "inboxkitten.com", "inboxproxy.com", "incognitomail.org", "instantemailaddress.com",
    "jourrapide.com", "junkmail.com", "kasmail.com", "klzlk.com", "koszmail.pl",
    "lroid.com", "maildrop.cc", "mailcatch.com", "mailcheat.com", "mailde.de",
    "maildrop.com", "mailexpire.com", "mailforspam.com", "mailhazard.com", "mailhazard.us",
    "mailimate.com", "mailinator.com", "mailinator.net", "mailinator2.com", "mailnesia.com",
    "mailnull.com", "mailsac.com", "mailtemp.top", "mailtothis.com", "meltmail.com",
    "mintemail.com", "mohmal.com", "mohmal.in", "mohmal.im", "mytrashmail.com",
    "mytemp.email", "mytempemail.com", "nada.ltd", "nada.email", "noclickemail.com",
    "nomail.xl.cx", "nospam.ze.tc", "nowmymail.com", "objectmail.com", "oneoffemail.com",
    "onewaymail.com", "ourproject.org", "pookmail.com", "pokemail.net", "quickemail.info",
    "rcpt.at", "reallymymail.com", "rhyta.com", "rootfest.net", "safetymail.info",
    "sharklasers.com", "shitmail.me", "shitmail.org", "shortmail.net", "smailpro.com",
    "sofort-mail.de", "sogetthis.com", "spambox.us", "spamex.com", "spamfree24.org",
    "spamgourmet.com", "spamherelots.com", "spamhole.com", "spaminator.de", "spaml.de",
    "spammotel.com", "spamspot.com", "superrito.com", "teleworm.us", "temp-mail.com",
    "temp-mail.de", "temp-mail.io", "temp-mail.org", "temp-mail.ru", "tempail.com",
    "tempm.com", "tempmail.altmails.com", "tempmail.biz", "tempmail.com", "tempmail.de",
    "tempmail.eu", "tempmail.in", "tempmail.io", "tempmail.net", "tempmail.ninja",
    "tempmail.plus", "tempmail.us", "tempmail24.com", "tempmailaddress.com", "tempmailbox.net",
    "tempmailin.com", "tempmailo.com", "tempmailer.net", "temporary-mail.net", "temporarymail.com",
    "temporarymail.net", "tempr.email", "thespambox.com", "throwawaymail.com", "throwawayemailaddress.com",
    "ticket-mail.com", "tmail.com", "tmail.ws", "tmailor.com", "tmailo.com",
    "trash-mail.at", "trash-mail.com", "trash-mail.de", "trash-me.com", "trashmail.at",
    "trashmail.com", "trashmail.de", "trashmail.io", "trashmail.me", "trashmail.net",
    "trashmail.org", "trashmailer.com", "trashymail.com", "trbvm.com", "tuamaeaquitem.com",
    "uggsrock.com", "vmani.com", "walkmail.net", "wegwerfadresse.de", "wegwerfemail.de",
    "wegwerfmail.de", "wegwerfmail.net", "wegwerfmail.org", "whyspam.me", "yep.it",
    "yopmail.com", "yopmail.fr", "yopmail.net", "ypmail.webcam", "zeroe.ml",
    "zoemail.com", "zippymail.info"
}

def is_disposable_email(email: Optional[str]) -> bool:
    """
    Checks if an email belongs to a known temporary/disposable domain.
    """
    if not email or not isinstance(email, str):
        return False
    parts = email.strip().lower().split("@")
    if len(parts) != 2:
        return False
    domain = parts[1].strip()
    return domain in DISPOSABLE_EMAIL_DOMAINS

# Pre-warmed DNS Cache with top global and hospitality email providers
_MX_DOMAIN_CACHE = {
    "gmail.com": (True, "Pre-verified top provider"),
    "googlemail.com": (True, "Pre-verified top provider"),
    "yahoo.com": (True, "Pre-verified top provider"),
    "ymail.com": (True, "Pre-verified top provider"),
    "outlook.com": (True, "Pre-verified top provider"),
    "hotmail.com": (True, "Pre-verified top provider"),
    "live.com": (True, "Pre-verified top provider"),
    "msn.com": (True, "Pre-verified top provider"),
    "icloud.com": (True, "Pre-verified top provider"),
    "me.com": (True, "Pre-verified top provider"),
    "mac.com": (True, "Pre-verified top provider"),
    "aol.com": (True, "Pre-verified top provider"),
    "protonmail.com": (True, "Pre-verified top provider"),
    "proton.me": (True, "Pre-verified top provider"),
    "zoho.com": (True, "Pre-verified top provider"),
    "innrly.com": (True, "Pre-verified official domain"),
    "hilton.com": (True, "Pre-verified corporate domain"),
    "marriott.com": (True, "Pre-verified corporate domain"),
    "hyatt.com": (True, "Pre-verified corporate domain"),
    "ihg.com": (True, "Pre-verified corporate domain"),
    "wyndhamhotels.com": (True, "Pre-verified corporate domain"),
    "choicehotels.com": (True, "Pre-verified corporate domain"),
    "bestwestern.com": (True, "Pre-verified corporate domain"),
    "accor.com": (True, "Pre-verified corporate domain"),
}

def has_valid_mx_record(email: Optional[str], timeout: float = 1.5) -> tuple[bool, str]:
    """
    Validates if an email's domain actually exists and has configured mail exchangers (MX records).
    Implements in-memory caching and fail-safe timeout handling to maintain sub-100ms response times.
    """
    if not email or not isinstance(email, str):
        return False, "Missing email address"
    
    parts = email.strip().lower().split("@")
    if len(parts) != 2 or not parts[1].strip():
        return False, "Invalid email format"
    
    domain = parts[1].strip()
    
    # 1. Fast Path: Check in-memory cache (sub-millisecond)
    if domain in _MX_DOMAIN_CACHE:
        return _MX_DOMAIN_CACHE[domain]
    
    # 2. Query DNS with primary anycast resolvers + system fallback
    try:
        resolver = dns.resolver.Resolver(configure=True)
        # Prepend fast anycast DNS servers (Google + Cloudflare)
        resolver.nameservers = ["8.8.8.8", "1.1.1.1", "8.8.4.4"] + list(resolver.nameservers)
        resolver.timeout = timeout
        resolver.lifetime = timeout + 0.5
        
        try:
            mx_records = resolver.resolve(domain, 'MX')
            if mx_records:
                _MX_DOMAIN_CACHE[domain] = (True, "Valid MX")
                return True, "Valid MX"
        except (dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            # Fallback to A record per RFC 5321
            try:
                a_records = resolver.resolve(domain, 'A')
                if a_records:
                    _MX_DOMAIN_CACHE[domain] = (True, "Valid A record fallback")
                    return True, "Valid A record fallback"
            except Exception:
                pass
        except dns.resolver.NXDOMAIN:
            _MX_DOMAIN_CACHE[domain] = (False, "Domain does not exist (NXDOMAIN)")
            return False, "Domain does not exist (NXDOMAIN)"
    except Exception as e:
        # In case of network timeout or DNS glitch, fail open to avoid false rejections
        print(f"[DNS Validator] DNS lookup note for {domain}: {e}")
        return True, "DNS lookup bypassed (timeout/error)"
    
    _MX_DOMAIN_CACHE[domain] = (False, "No mail exchanger records configured for domain")
    return False, "No mail exchanger records configured for domain"

# Curated Anti-Spam / Phishing Keywords & Scam Signatures
SPAM_KEYWORDS = [
    # Crypto & Financial Scams
    "bitcoin", "btc", "ethereum", "crypto", "cryptocurrency", "coinbase", "binance",
    "wallet", "bitcoin transfer", "crypto transfer", "payment received", "payment pending",
    "wire transfer", "bank transfer", "transaction id", "claim your", "verify your account",
    "verify account", "confirm your account", "login now", "click here", "read now",
    "read >>", "new transfer", "fund transfer", "withdrawal", "prize", "winner",
    "urgent action", "security alert", "account suspended", "wallet balance", "blockchain",
    "trustwallet", "metamask", "seed phrase", "recovery phrase",

    # Phishing / Scam Link Domains & Shorteners
    "graph.org", "telegra.ph", "t.me/", "bit.ly", "tinyurl.com", "cutt.ly", "is.gd",
    "shorturl.at", "ubip.me", "uberip.com",

    # Generic Spam / SEO Spam / Blackhat
    "casino", "viagra", "cialis", "poker", "guest post", "buy backlinks", "seo ranking service",
    "whatsapp group", "telegram channel"
]

def detect_spam_content(payload) -> tuple[bool, Optional[str]]:
    """
    Analyzes submitted form payload for automated spam bot patterns,
    phishing link injections in names/company fields, and crypto scam keywords.
    Returns (True, reason) if spam, or (False, None) if clean.
    """
    if not payload:
        return False, None

    # Extract field values
    name = getattr(payload, "name", "") or (payload.get("name") if isinstance(payload, dict) else "") or ""
    company = getattr(payload, "company", "") or (payload.get("company") if isinstance(payload, dict) else "") or ""
    message = getattr(payload, "message", "") or (payload.get("message") if isinstance(payload, dict) else "") or ""
    email = getattr(payload, "email", "") or (payload.get("email") if isinstance(payload, dict) else "") or ""
    role = getattr(payload, "role", "") or (payload.get("role") if isinstance(payload, dict) else "") or ""
    properties = getattr(payload, "properties", "") or (payload.get("properties") if isinstance(payload, dict) else "") or ""
    pms = getattr(payload, "pms", "") or (payload.get("pms") if isinstance(payload, dict) else "") or ""
    subSource = getattr(payload, "subSource", "") or (payload.get("subSource") if isinstance(payload, dict) else "") or ""
    
    # Onboarding details if present
    companyDetails = getattr(payload, "companyDetails", None) or (payload.get("companyDetails") if isinstance(payload, dict) else None)
    if companyDetails:
        c_name = getattr(companyDetails, "companyName", "") or (companyDetails.get("companyName") if isinstance(companyDetails, dict) else "") or ""
        c_auth = getattr(companyDetails, "authorizedPerson", "") or (companyDetails.get("authorizedPerson") if isinstance(companyDetails, dict) else "") or ""
        company = f"{company} {c_name}"
        name = f"{name} {c_auth}"

    # 1. Check for URL / Link / Phishing markers injected into Name or Company fields
    for field_label, field_val in [("name", name), ("company", company)]:
        if field_val and isinstance(field_val, str):
            if re.search(r'https?://|[a-z0-9-]+\.(?:org|com|net|xyz|ru|link|io|me|top)/[^\s]+|>>|<<|graph\.org|t\.me/|telegra\.ph', field_val, re.IGNORECASE):
                return True, f"Suspicious URL/Link marker injected in {field_label}: '{field_val[:50]}'"

    # 2. Check all text content against curated Spam & Phishing keywords
    combined_text = f"{name} {company} {message} {email} {role} {properties} {pms} {subSource}".strip()
    if combined_text:
        c_lower = combined_text.lower()
        for kw in SPAM_KEYWORDS:
            if "/" in kw or "." in kw or " " in kw or ">>" in kw:
                if kw in c_lower:
                    return True, f"Spam/Phishing phrase/link match: '{kw}'"
            else:
                pattern = r'\b' + re.escape(kw) + r'\b'
                if re.search(pattern, c_lower):
                    return True, f"Spam/Phishing keyword match: '{kw}'"

    return False, None

# Client IP & Anti-Bot Security Helpers
def get_real_client_ip(request: Request) -> str:
    """
    Extracts the genuine visitor IP address across Cloudflare (CF-Connecting-IP),
    True-Client-IP, X-Forwarded-For, and Nginx X-Real-IP reverse proxy headers.
    """
    if not request:
        return "127.0.0.1"
    cf_ip = request.headers.get("cf-connecting-ip")
    if cf_ip and cf_ip.strip():
        return cf_ip.strip()
    true_ip = request.headers.get("true-client-ip")
    if true_ip and true_ip.strip():
        return true_ip.strip()
    x_forwarded = request.headers.get("x-forwarded-for")
    if x_forwarded and x_forwarded.strip():
        return x_forwarded.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"

def verify_recaptcha_token(token: Optional[str], client_ip: str) -> Tuple[bool, str, Optional[float]]:
    """
    Validates human verification / bot protection:
    1. Rejects missing, empty, or dummy test tokens outright.
    2. Validates token with Google's siteverify API using RECAPTCHA_SECRET_KEY.
    3. Enforces strict score threshold (>= 0.5) for reCAPTCHA v3.
    """
    if not token or not str(token).strip():
        return False, "Missing human verification token", None

    token_str = str(token).strip()
    
    # Reject test bypass tokens in production
    if token_str.upper() in ("TEST_BYPASS_TOKEN", "BYPASS", "TEST", "DUMMY") or len(token_str) < 20:
        return False, "Invalid human verification token format. Test bypass tokens are rejected.", None

    secret = os.environ.get("RECAPTCHA_SECRET_KEY", "6LcVJrkkAAAAAJNlZkxKzz1CcuhI0BpQmhDggVrA").strip()
    if not secret:
        # Check site_settings database table as fallback
        try:
            conn = get_db_connection()
            cur = conn.cursor(dictionary=True)
            cur.execute("SELECT setting_value FROM site_settings WHERE setting_key = 'recaptcha_secret_key'")
            row = cur.fetchone()
            if row and row.get("setting_value"):
                secret = row["setting_value"].strip()
            cur.close()
            conn.close()
        except Exception:
            pass

    if not secret:
        return False, "reCAPTCHA server configuration error (secret key not found)", None

    try:
        url = "https://www.google.com/recaptcha/api/siteverify"
        post_data = urllib.parse.urlencode({
            "secret": secret,
            "response": token_str,
            "remoteip": client_ip
        }).encode("utf-8")
        
        req = urllib.request.Request(url, data=post_data, headers={"User-Agent": "Innrly-AntiSpam/1.0"})
        with urllib.request.urlopen(req, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
            success = result.get("success", False)
            score = result.get("score")
            
            if not success:
                error_codes = result.get("error-codes", [])
                return False, f"reCAPTCHA validation failed ({error_codes})", score
                
            min_score = float(os.environ.get("RECAPTCHA_MIN_SCORE", "0.5"))
            if score is not None and score < min_score:
                return False, f"reCAPTCHA score too low ({score:.2f} < {min_score:.2f})", score
                
            return True, "Valid human verification", score
    except Exception as e:
        print(f"[Anti-Spam] Google reCAPTCHA server verification error: {e}")
        return False, f"Verification service error: {e}", None

# Lead Disk Logging Setup
LEAD_LOGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "leads")
os.makedirs(LEAD_LOGS_DIR, exist_ok=True)

def ensure_lead_logs_dir():
    os.makedirs(LEAD_LOGS_DIR, exist_ok=True)

def get_disk_log_file_path(date_obj=None):
    ensure_lead_logs_dir()
    d = date_obj or datetime.utcnow()
    date_str = d.strftime("%Y-%m-%d")
    return os.path.join(LEAD_LOGS_DIR, f"leads-{date_str}.jsonl")

def append_disk_log(log_entry: dict):
    try:
        ensure_lead_logs_dir()
        date_obj = datetime.utcnow()
        if log_entry.get("timestamp"):
            try:
                date_obj = datetime.fromisoformat(log_entry["timestamp"].replace("Z", ""))
            except Exception:
                pass
        filepath = get_disk_log_file_path(date_obj)
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[LeadLogger] Error writing disk log: {e}")

def update_disk_log(log_id: str, updates: dict):
    try:
        ensure_lead_logs_dir()
        import glob
        for filepath in glob.glob(os.path.join(LEAD_LOGS_DIR, "leads-*.jsonl")):
            modified = False
            lines = []
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if not line_str:
                        continue
                    try:
                        entry = json.loads(line_str)
                        if entry.get("log_id") == log_id:
                            entry.update(updates)
                            modified = True
                        lines.append(json.dumps(entry, ensure_ascii=False))
                    except Exception:
                        lines.append(line_str)
            if modified:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write("\n".join(lines) + "\n")
                break
    except Exception as e:
        print(f"[LeadLogger] Error updating disk log for {log_id}: {e}")

def delete_disk_log_by_id(log_id_or_prefix: str) -> int:
    deleted_count = 0
    try:
        ensure_lead_logs_dir()
        import glob
        for filepath in glob.glob(os.path.join(LEAD_LOGS_DIR, "leads-*.jsonl")):
            modified = False
            remaining_lines = []
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if not line_str:
                        continue
                    try:
                        entry = json.loads(line_str)
                        curr_id = entry.get("log_id", "")
                        if curr_id == log_id_or_prefix or curr_id.startswith(log_id_or_prefix):
                            deleted_count += 1
                            modified = True
                        else:
                            remaining_lines.append(line_str)
                    except Exception:
                        remaining_lines.append(line_str)
            if modified:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write("\n".join(remaining_lines) + ("\n" if remaining_lines else ""))
    except Exception as e:
        print(f"[LeadLogger] Error deleting disk logs for {log_id_or_prefix}: {e}")
    return deleted_count

def read_all_disk_logs() -> List[dict]:
    ensure_lead_logs_dir()
    import glob
    logs = []
    for filepath in sorted(glob.glob(os.path.join(LEAD_LOGS_DIR, "leads-*.jsonl")), reverse=True):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                for line in f:
                    line_str = line.strip()
                    if line_str:
                        try:
                            logs.append(json.loads(line_str))
                        except Exception:
                            pass
        except Exception as e:
            print(f"[LeadLogger] Error reading log file {filepath}: {e}")
    logs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return logs

# SMTP Configurations (Dynamically fetched from DB with .env fallback)
def get_smtp_config() -> dict:
    """
    Dynamically loads SMTP configuration from site_settings database table,
    falling back to environment variables.
    """
    config = {
        "host": os.environ.get("SMTP_HOST", "smtp.office365.com"),
        "port": int(os.environ.get("SMTP_PORT", "587")),
        "user": os.environ.get("SMTP_USER", "donotreply@innrly.com"),
        "password": os.environ.get("SMTP_PASSWORD", "Laplace9!"),
        "from_email": os.environ.get("EMAIL_FROM", "donotreply@innrly.com")
    }
    try:
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key VARCHAR(191) PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        cur.execute("SELECT setting_key, setting_value FROM site_settings WHERE setting_key IN ('smtp_host', 'smtp_port', 'smtp_user', 'smtp_password', 'email_from', 'admin_email')")
        rows = cur.fetchall()
        for r in rows:
            k = r.get("setting_key")
            v = r.get("setting_value")
            if k == "smtp_host" and v:
                config["host"] = v.strip()
            elif k == "smtp_port" and v:
                try:
                    config["port"] = int(v.strip())
                except ValueError:
                    pass
            elif k == "smtp_user" and v:
                config["user"] = v.strip()
            elif k == "smtp_password" and v:
                config["password"] = v
            elif k == "email_from" and v:
                config["from_email"] = v.strip()
            elif k == "admin_email" and v:
                config["admin_email"] = v.strip()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[SMTP Config] Warning: DB lookup failed ({e}), using environment/default config.")
    return config

EMAIL_LOGO_CID = "innrly-logo"
_BACKEND_DIR = Path(__file__).resolve().parent
EMAIL_LOGO_CANDIDATES = [
    _BACKEND_DIR / "assets" / "innrly-logo.png",
    _BACKEND_DIR.parent / "frontend" / "public" / "innrly-logo.png",
    _BACKEND_DIR.parent / "frontend" / "public" / "uploads" / "innrly-logo.png",
    _BACKEND_DIR.parent / "frontend" / "dist" / "client" / "innrly-logo.png",
]


def _resolve_email_logo_path() -> Optional[Path]:
    for candidate in EMAIL_LOGO_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _build_email_message(from_email: str, to_header: str, subject: str, html_content: str) -> MIMEMultipart:
    logo_path = _resolve_email_logo_path()
    use_inline_logo = f"cid:{EMAIL_LOGO_CID}" in html_content and logo_path is not None
    if use_inline_logo:
        root = MIMEMultipart("related")
        alt = MIMEMultipart("alternative")
        alt.attach(MIMEText(html_content, "html"))
        root.attach(alt)
        logo_img = MIMEImage(logo_path.read_bytes(), _subtype="png")
        logo_img.add_header("Content-ID", f"<{EMAIL_LOGO_CID}>")
        logo_img.add_header("Content-Disposition", "inline", filename="innrly-logo.png")
        root.attach(logo_img)
    else:
        root = MIMEMultipart("alternative")
        root.attach(MIMEText(html_content, "html"))

    root["Subject"] = subject
    root["From"] = from_email
    root["To"] = to_header
    return root


def send_email_safe(to_email: Union[str, List[str]], subject: str, html_content: str) -> tuple[bool, Optional[str]]:
    smtp_cfg = get_smtp_config()
    host = smtp_cfg["host"]
    port = smtp_cfg["port"]
    user = smtp_cfg["user"]
    password = smtp_cfg["password"]
    from_email = smtp_cfg["from_email"]
    
    if isinstance(to_email, list):
        recipients = [e.strip() for e in to_email if e and e.strip()]
        to_header = ", ".join(recipients)
    else:
        recipients = [e.strip() for e in to_email.split(",") if e.strip()]
        to_header = to_email.strip()
        
    if not recipients:
        return False, "No recipient email provided"
        
    try:
        msg = _build_email_message(from_email, to_header, subject, html_content)
        
        with smtplib.SMTP(host, port, timeout=15) as server:
            if user and password:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(user, password)
            server.sendmail(from_email, recipients, msg.as_string())
        print(f"Email sent successfully to {to_header} via {host}:{port}")
        return True, None
    except Exception as e:
        err_msg = str(e)
        print(f"Warning: Failed to send email to {to_header}: {err_msg}")
        return False, err_msg

# Standardized Email Color Palette & Template Helpers
EMAIL_COLORS = {
    "bg_page": "#F8FAFC",
    "bg_card": "#FFFFFF",
    "bg_header": "#0F172A",
    "bg_subtle": "#F8FAFC",
    "bg_subhead": "#F1F5F9",
    "bg_badge": "#EEF2FF",
    "border": "#E2E8F0",
    "divider": "#F1F5F9",
    "accent": "#4F46E5",
    "accent_text": "#4338CA",
    "text_primary": "#0F172A",
    "text_body": "#334155",
    "text_label": "#475569",
    "text_muted": "#64748B",
    "text_on_dark": "#FFFFFF",
    "text_on_dark_muted": "#94A3B8",
}

def get_email_template(
    title: str,
    content: str,
    preheader: str = "",
    category: str = "Innrly Notification",
) -> str:
    current_year = datetime.utcnow().year
    safe_title = html.escape(str(title or "Innrly"), quote=True)
    safe_category = html.escape(str(category or "Innrly Notification"), quote=True)
    safe_preheader = html.escape(str(preheader or ""), quote=True)
    c = EMAIL_COLORS

    preheader_html = (
        f'<div style="display:none;font-size:1px;color:{c["bg_page"]};line-height:1px;'
        f'max-height:0px;max-width:0px;opacity:0;overflow:hidden;">{safe_preheader}</div>'
        if safe_preheader
        else ""
    )

    logo_path = _resolve_email_logo_path()
    header_brand_html = (
        f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:0 auto;">'
        f'<tr><td align="center" bgcolor="#FFFFFF" style="background-color:#FFFFFF;border-radius:10px;padding:10px 18px;">'
        f'<img src="cid:{EMAIL_LOGO_CID}" alt="Innrly" width="118" height="63" '
        f'style="display:block;margin:0 auto;border:0;outline:none;text-decoration:none;'
        f'width:118px;height:63px;color:{c["text_primary"]};font-size:22px;font-weight:800;letter-spacing:0.04em;" />'
        f'</td></tr></table>'
        if logo_path is not None
        else f'<div style="color:{c["text_on_dark"]};font-size:24px;font-weight:800;letter-spacing:0.04em;line-height:1.2;">Innrly</div>'
    )

    return f"""<!DOCTYPE html>
<html lang="en" xmlns="http://www.w3.org/1999/xhtml">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <meta name="x-apple-disable-message-reformatting">
    <title>{safe_title}</title>
    <style>
        body, table, td, a {{
            -webkit-text-size-adjust: 100%;
            -ms-text-size-adjust: 100%;
        }}
        table, td {{
            mso-table-lspace: 0pt;
            mso-table-rspace: 0pt;
        }}
        body {{
            margin: 0 !important;
            padding: 0 !important;
            background-color: {c["bg_page"]};
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            color: {c["text_body"]};
        }}
        @media only screen and (max-width: 620px) {{
            .email-container {{
                width: 100% !important;
            }}
            .email-padding {{
                padding: 24px 20px !important;
            }}
            .email-footer-padding {{
                padding: 20px !important;
            }}
            .details-th {{
                width: 40% !important;
            }}
        }}
    </style>
</head>
<body style="margin:0;padding:0;background-color:{c["bg_page"]};font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:{c["text_body"]};-webkit-font-smoothing:antialiased;">
    {preheader_html}
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background-color:{c["bg_page"]};margin:0;padding:0;width:100%;">
        <tr>
            <td align="center" style="padding:32px 16px;">
                <!--[if mso]>
                <table role="presentation" align="center" border="0" cellspacing="0" cellpadding="0" width="600">
                <tr>
                <td>
                <![endif]-->
                <table role="presentation" class="email-container" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;background-color:{c["bg_card"]};border:1px solid {c["border"]};border-radius:12px;overflow:hidden;border-collapse:separate;">
                    <tr>
                        <td style="background-color:{c["accent"]};height:4px;font-size:0;line-height:0;">&nbsp;</td>
                    </tr>
                    <tr>
                        <td align="center" style="background-color:{c["bg_header"]};padding:28px 32px;">
                            {header_brand_html}
                            <div style="color:{c["text_on_dark_muted"]};font-size:12px;font-weight:500;letter-spacing:0.06em;text-transform:uppercase;margin-top:8px;">{safe_category}</div>
                        </td>
                    </tr>
                    <tr>
                        <td class="email-padding" style="padding:36px 40px;color:{c["text_body"]};font-size:15px;line-height:1.6;">
                            {content}
                        </td>
                    </tr>
                    <tr>
                        <td class="email-footer-padding" align="center" style="background-color:{c["bg_subtle"]};padding:24px 40px;border-top:1px solid {c["border"]};font-size:12px;line-height:1.6;color:{c["text_muted"]};">
                            &copy; {current_year} Innrly LLC. All rights reserved.<br>
                            4276 Hwy 51, LaPlace, LA 70068<br>
                            Questions? Contact us at <a href="mailto:support@innrly.com" style="color:{c["accent"]};text-decoration:none;font-weight:600;">support@innrly.com</a>.
                        </td>
                    </tr>
                </table>
                <!--[if mso]>
                </td>
                </tr>
                </table>
                <![endif]-->
            </td>
        </tr>
    </table>
</body>
</html>"""


def _get_field(obj, key: str, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        val = obj.get(key, default)
    else:
        val = getattr(obj, key, default)
    return default if val is None else val


def _esc(value, fallback: str = "N/A") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return html.escape(text, quote=True) if text else fallback


def _format_address(address: str, city: str, state: str, zip_code: str) -> str:
    state_zip = " ".join(part for part in [state.strip(), zip_code.strip()] if part)
    parts = [part for part in [address.strip(), city.strip(), state_zip] if part]
    return _esc(", ".join(parts)) if parts else "N/A"


def _format_mailto(email_val) -> str:
    text = str(email_val or "").strip()
    if not text:
        return "N/A"
    safe = html.escape(text, quote=True)
    return f'<a href="mailto:{safe}" style="color:{EMAIL_COLORS["accent"]};text-decoration:none;">{safe}</a>'


def _format_tel(phone_val) -> str:
    text = str(phone_val or "").strip()
    if not text:
        return "N/A"
    safe_display = html.escape(text, quote=True)
    tel_digits = re.sub(r"[^+\d]", "", text)
    if not tel_digits:
        return safe_display
    return f'<a href="tel:{tel_digits}" style="color:{EMAIL_COLORS["accent"]};text-decoration:none;">{safe_display}</a>'


def _format_pms(pms_val, pms_other_val) -> str:
    pms_str = str(pms_val or "").strip()
    other_str = str(pms_other_val or "").strip()
    if pms_str.lower() == "other" and other_str:
        return _esc(f"{pms_str} - {other_str}")
    return _esc(pms_str or other_str)


def _heading_html(text: str) -> str:
    return (
        f'<h1 style="color:{EMAIL_COLORS["text_primary"]};font-size:22px;font-weight:700;'
        f'line-height:1.3;margin:0 0 16px 0;">{html.escape(text, quote=True)}</h1>'
    )


def _para_html(inner_html: str, margin_bottom: int = 16) -> str:
    return (
        f'<p style="color:{EMAIL_COLORS["text_body"]};font-size:15px;line-height:1.6;'
        f'margin:0 0 {margin_bottom}px 0;">{inner_html}</p>'
    )


def _cta_button_html(label: str, url: str) -> str:
    safe_label = html.escape(label, quote=True)
    safe_url = html.escape(url, quote=True)
    c = EMAIL_COLORS
    return f"""<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:24px 0 8px 0;">
    <tr>
        <td align="center" bgcolor="{c["accent"]}" style="background-color:{c["accent"]};border-radius:8px;">
            <a href="{safe_url}" target="_blank" style="display:inline-block;padding:12px 24px;font-size:15px;font-weight:600;color:#FFFFFF;text-decoration:none;border-radius:8px;">{safe_label}</a>
        </td>
    </tr>
</table>"""


def _build_details_table_html(
    rows: List[Tuple[str, str]],
    section_title: Optional[str] = None,
    sub_header: Optional[str] = None,
) -> str:
    c = EMAIL_COLORS
    heading_html = (
        f'<h2 style="color:{c["text_primary"]};font-size:16px;font-weight:700;'
        f'margin:24px 0 10px 0;">{html.escape(section_title, quote=True)}</h2>'
        if section_title
        else ""
    )

    tr_items = []
    if sub_header:
        tr_items.append(
            f'<tr><th colspan="2" align="left" style="padding:10px 14px;background-color:{c["bg_subhead"]};'
            f'color:{c["text_primary"]};font-size:13px;font-weight:700;text-align:left;'
            f'border-bottom:1px solid {c["border"]};">{html.escape(sub_header, quote=True)}</th></tr>'
        )

    total = len(rows)
    for idx, (label, val_html) in enumerate(rows):
        border_style = "" if idx == total - 1 else f"border-bottom:1px solid {c['divider']};"
        tr_items.append(
            f'<tr>'
            f'<th class="details-th" align="left" valign="top" style="width:36%;padding:11px 14px;'
            f'background-color:{c["bg_subtle"]};color:{c["text_label"]};font-size:13px;font-weight:600;'
            f'text-align:left;{border_style}">{html.escape(label, quote=True)}</th>'
            f'<td align="left" valign="top" style="padding:11px 14px;background-color:{c["bg_card"]};'
            f'color:{c["text_primary"]};font-size:14px;line-height:1.5;{border_style}">{val_html}</td>'
            f'</tr>'
        )

    return (
        f'{heading_html}'
        f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="width:100%;border-collapse:separate;border-spacing:0;border:1px solid {c["border"]};'
        f'border-radius:8px;overflow:hidden;margin:0 0 20px 0;">'
        f'{"".join(tr_items)}'
        f'</table>'
    )


def _build_onboarding_sections_html(
    company_obj,
    users_list,
    properties_list,
    agree_val=True,
    include_decision_maker: bool = False,
) -> str:
    c = EMAIL_COLORS
    c_name = _esc(_get_field(company_obj, "companyName"))
    c_auth = _esc(_get_field(company_obj, "authorizedPerson"), "there")
    c_email = str(_get_field(company_obj, "email", "") or "").strip()
    c_mobile = str(_get_field(company_obj, "mobile", "") or "").strip()
    c_work = str(_get_field(company_obj, "work", "") or "").strip()
    c_address = _format_address(
        str(_get_field(company_obj, "address", "") or ""),
        str(_get_field(company_obj, "city", "") or ""),
        str(_get_field(company_obj, "state", "") or ""),
        str(_get_field(company_obj, "zip", "") or ""),
    )
    c_decision_maker = str(_get_field(company_obj, "decisionMaker", "") or "").strip()

    account_rows: List[Tuple[str, str]] = [
        ("Company Name", c_name),
        ("Authorized Person", c_auth),
    ]
    if include_decision_maker and c_decision_maker:
        dl = c_decision_maker.lower()
        decision_label = "Yes" if dl == "yes" else ("No" if dl == "no" else _esc(c_decision_maker))
        account_rows.append(("Decision Maker", decision_label))
    account_rows.extend([
        ("Corporate Address", c_address),
        ("Mobile", _format_tel(c_mobile)),
        ("Work", _format_tel(c_work)),
        ("Email", _format_mailto(c_email)),
    ])
    account_html = _build_details_table_html(account_rows, section_title="Account Information")

    user_rows: List[Tuple[str, str]] = []
    for idx, u in enumerate(users_list or [], start=1):
        u_name = _esc(_get_field(u, "name"))
        u_email = _format_mailto(_get_field(u, "email", ""))
        u_phone = _format_tel(_get_field(u, "phone", ""))
        user_rows.append((f"User {idx}", f"{u_name}<br>{u_email}<br>{u_phone}"))
    if not user_rows:
        user_rows.append(("Users", "No users provided."))
    users_html = _build_details_table_html(user_rows, section_title="User Information")

    property_blocks = []
    for idx, p in enumerate(properties_list or [], start=1):
        p_rooms_raw = _get_field(p, "rooms")
        p_rooms = _esc(p_rooms_raw) if p_rooms_raw not in (None, "") else "N/A"
        prop_rows = [
            ("Property Name", _esc(_get_field(p, "propertyName"))),
            ("Property Code", _esc(_get_field(p, "propertyCode"))),
            ("Property Address", _esc(_get_field(p, "address"))),
            ("Manager", _esc(_get_field(p, "managerName"))),
            ("Manager Email", _format_mailto(_get_field(p, "managerEmail", ""))),
            ("Manager Mobile", _format_tel(_get_field(p, "managerMobile", ""))),
            ("Total Rooms", p_rooms),
            ("PMS", _format_pms(_get_field(p, "pms"), _get_field(p, "pmsOther"))),
            ("Brand", _esc(_get_field(p, "brand"))),
            ("Point of Contact", _esc(_get_field(p, "contactPerson"))),
        ]
        property_blocks.append(
            _build_details_table_html(
                prop_rows,
                section_title="Property Information" if idx == 1 else None,
                sub_header=f"Property {idx}",
            )
        )
    if not property_blocks:
        property_blocks.append(
            _build_details_table_html([("Properties", "No properties provided.")], section_title="Property Information")
        )
    properties_html = "\n".join(property_blocks)

    confirmation_text = "Agree" if agree_val is not False else "Not Agreed"
    agreement_html = (
        f'<div style="margin:20px 0 0 0;padding:14px 16px;border:1px solid {c["border"]};'
        f'border-radius:8px;background-color:{c["bg_subtle"]};color:{c["text_muted"]};font-size:13px;line-height:1.5;">'
        f'By submitting this application, you acknowledge and agree to the '
        f'<a href="https://innrly.com/legal/terms" style="color:{c["accent"]};text-decoration:none;">Terms and Conditions</a> and '
        f'<a href="https://innrly.com/legal/privacy" style="color:{c["accent"]};text-decoration:none;">Privacy Policy</a>. '
        f'Confirmation: <strong style="color:{c["text_primary"]};">{confirmation_text}</strong>'
        f'</div>'
    )

    return f"{account_html}\n{users_html}\n{properties_html}\n{agreement_html}"


def trigger_lead_emails(payload) -> tuple[bool, Optional[str]]:
    # Final safety check: if payload contains spam keywords or phishing links, skip all emails
    is_spam, spam_reason = detect_spam_content(payload)
    if is_spam:
        print(f"[Anti-Spam] trigger_lead_emails: Skipped email dispatch due to spam content ({spam_reason})")
        return True, None

    submitter_email = None
    submitter_subject = ""
    submitter_body = ""
    submitter_category = "Innrly Notification"
    submitter_preheader = ""

    kind = _get_field(payload, "kind")
    source = _get_field(payload, "source")
    email = _get_field(payload, "email")
    work_email = _get_field(payload, "work_email")
    workEmail = _get_field(payload, "workEmail")
    contactEmail = _get_field(payload, "contactEmail")
    subSource = _get_field(payload, "subSource")
    name = _get_field(payload, "name")
    company = _get_field(payload, "company")
    phone = _get_field(payload, "phone")
    properties = _get_field(payload, "properties")
    message = _get_field(payload, "message")
    role = _get_field(payload, "role")
    pms = _get_field(payload, "pms")
    companyDetails = _get_field(payload, "companyDetails")
    usersList = _get_field(payload, "users")
    propertiesList = _get_field(payload, "propertiesList")
    agreeVal = _get_field(payload, "agree")

    lead_email = email or work_email or workEmail or contactEmail
    lead_type_label = str(kind or source or "Lead")
    sales_subject = f"[Lead Alert] New {lead_type_label} Submission"
    sales_rows: List[Tuple[str, str]] = []
    sales_custom_content = None

    if kind == "newsletter":
        submitter_email = lead_email
        submitter_subject = "Welcome to the Innrly Newsletter"
        submitter_category = "Newsletter Confirmation"
        submitter_preheader = "You're subscribed to Innrly's monthly hospitality tech insights."
        unsub_url = f"https://innrly.com/unsubscribe?email={urllib.parse.quote_plus(str(lead_email or ''))}"
        submitter_body = (
            _heading_html("Welcome to the Innrly Newsletter!")
            + _para_html(
                "Thank you for subscribing to the Innrly monthly newsletter. We are excited to share hospitality tech insights, "
                "night audit automation tips, and back-office best practices directly to your inbox."
            )
            + _para_html("If you didn't sign up for this newsletter, you can safely unsubscribe below.", margin_bottom=8)
            + _cta_button_html("Unsubscribe", unsub_url)
        )

        sales_rows = [
            ("Source", "Newsletter Subscription"),
            ("Email", _format_mailto(lead_email)),
            ("Sub-Source", _esc(subSource)),
        ]

    elif source == "contact":
        submitter_email = lead_email
        submitter_subject = "We've Received Your Inquiry"
        submitter_category = "Inquiry Confirmation"
        submitter_preheader = "Our hospitality solutions team has received your inquiry."
        contact_rows = [
            ("Name", _esc(name)),
            ("Email", _format_mailto(lead_email)),
            ("Company", _esc(company)),
            ("Phone", _format_tel(phone)),
            ("Properties", _esc(properties)),
            ("Message", _esc(message).replace("\n", "<br>")),
        ]
        submitter_body = (
            _heading_html("We've Received Your Inquiry")
            + _para_html(f"Hi {_esc(name, 'there')},")
            + _para_html(
                "Thank you for reaching out to Innrly! We have received your message and our hospitality solutions team "
                "is already reviewing it. You can expect a response from us within one business day."
            )
            + _para_html("Here is a summary of the details you submitted:", margin_bottom=12)
            + _build_details_table_html(contact_rows)
            + _para_html("In the meantime, feel free to explore our solutions or read our buyer's guide.", margin_bottom=8)
            + _cta_button_html("Explore Features", "https://innrly.com/features")
        )

        sales_rows = [("Source", "Contact Form")] + contact_rows

    elif source == "trial":
        submitter_email = lead_email
        submitter_subject = "Your 14-Day Free Trial Request"
        submitter_category = "Free Trial Request"
        submitter_preheader = "We are setting up your Innrly 14-day trial environment."
        trial_rows = [
            ("Name", _esc(name)),
            ("Email", _format_mailto(lead_email)),
            ("Company", _esc(company)),
            ("Role", _esc(role)),
            ("Phone", _format_tel(phone)),
            ("Properties", _esc(properties)),
            ("PMS", _esc(pms)),
        ]
        submitter_body = (
            _heading_html("Your 14-Day Free Trial Request")
            + _para_html(f"Hi {_esc(name, 'there')},")
            + _para_html(
                "Thank you for requesting a 14-day free trial of Innrly! We are setting up your sandbox environment. "
                "A member of our onboarding team will contact you shortly to schedule a quick 10-minute setup call and walk you through the platform."
            )
            + _para_html("Here are your registration details:", margin_bottom=12)
            + _build_details_table_html(trial_rows)
            + _para_html("We look forward to helping you automate your back office!", margin_bottom=8)
            + _cta_button_html("See Onboarding Guide", "https://innrly.com/onboarding")
        )

        sales_rows = [("Source", "Trial Request")] + trial_rows

    elif source == "onboarding":
        c = companyDetails
        if c:
            c_name = _esc(_get_field(c, "companyName"))
            c_auth = _esc(_get_field(c, "authorizedPerson"), "there")
            c_email = str(_get_field(c, "email", "") or "").strip()

            submitter_email = c_email
            submitter_subject = "Onboarding Application Received"
            submitter_category = "Onboarding Application"
            submitter_preheader = f"We received your onboarding application for {_get_field(c, 'companyName', 'your company')}."
            properties_count = len(propertiesList) if propertiesList else 0
            users_count = len(usersList) if usersList else 0

            submitter_sections = _build_onboarding_sections_html(
                c,
                usersList,
                propertiesList,
                agree_val=agreeVal,
                include_decision_maker=False,
            )
            submitter_body = (
                _heading_html("Onboarding Application Received")
                + _para_html(f"Hi {c_auth},")
                + _para_html(
                    f"Thank you for submitting your onboarding application for <strong>{c_name}</strong>. "
                    "We are thrilled to welcome you to the Innrly platform!"
                )
                + _para_html(
                    "Our implementation specialists are reviewing your company and property details to begin setting up "
                    "your integrations (PMS, M3/QuickBooks, banking, and related systems). We will contact you within 24 hours "
                    "to schedule your kickoff call."
                )
                + submitter_sections
                + _para_html("Thank you!<br><strong>The Innrly Team</strong>", margin_bottom=8)
                + _cta_button_html("Onboarding Portal", "https://innrly.com/onboarding")
            )

            sales_sections = _build_onboarding_sections_html(
                c,
                usersList,
                propertiesList,
                agree_val=agreeVal,
                include_decision_maker=True,
            )
            sales_summary_table = _build_details_table_html([
                ("Source", "Onboarding Application"),
                ("Users Count", str(users_count)),
                ("Properties Count", str(properties_count)),
            ])
            sales_custom_content = (
                _heading_html(f"New Lead Received ({lead_type_label})")
                + _para_html("A new lead submission was captured. Details are provided below:")
                + sales_summary_table
                + sales_sections
            )

    errors = []
    # Send Submitter Confirmation (blocked if disposable or invalid MX domain)
    if submitter_email and submitter_subject and submitter_body:
        is_disp = is_disposable_email(submitter_email)
        mx_valid, _ = has_valid_mx_record(submitter_email)
        if not is_disp and mx_valid:
            html_submitter = get_email_template(
                submitter_subject,
                submitter_body,
                preheader=submitter_preheader,
                category=submitter_category,
            )
            ok, err = send_email_safe(submitter_email, submitter_subject, html_submitter)
            if not ok:
                errors.append(f"Submitter email failed: {err}")
        else:
            print(f"[Anti-Spam] Skipped outbound confirmation email to invalid/disposable address: {submitter_email}")

    # Send Internal Lead Alert Notifications (sales@innrly.com & contact@innrly.com)
    if sales_custom_content or sales_rows:
        if sales_custom_content:
            sales_content = sales_custom_content
        else:
            sales_content = (
                _heading_html(f"New Lead Received ({lead_type_label})")
                + _para_html("A new lead submission was captured. Details are provided below:")
                + _build_details_table_html(sales_rows)
            )
        html_sales = get_email_template(
            sales_subject,
            sales_content,
            preheader=f"New {lead_type_label} submission received.",
            category="Internal Lead Alert",
        )

        # Primary internal recipient list
        notification_recipients = ["sales@innrly.com", "contact@innrly.com"]

        # Include any configured admin email if defined in settings
        smtp_cfg = get_smtp_config()
        configured_admin = smtp_cfg.get("admin_email")
        if configured_admin:
            for extra in configured_admin.split(","):
                clean_extra = extra.strip()
                if clean_extra and clean_extra.lower() not in [r.lower() for r in notification_recipients]:
                    notification_recipients.append(clean_extra)

        for recipient in notification_recipients:
            ok, err = send_email_safe(recipient, sales_subject, html_sales)
            if not ok:
                errors.append(f"Lead alert email to {recipient} failed: {err}")

    if errors:
        return False, "; ".join(errors)
    return True, None

def dispatch_lead_emails_background(payload_dict: dict, log_id: str):
    """
    Executes email dispatch asynchronously in the background so HTTP responses return in <50ms.
    Updates disk log and MySQL database with final email status.
    """
    try:
        payload = LeadPayload(**payload_dict)
        email_ok, email_err_msg = trigger_lead_emails(payload)
        email_status = "success" if email_ok else "failed"
        email_error = None if email_ok else email_err_msg
        
        # Update disk log
        update_disk_log(log_id, {
            "email_status": email_status,
            "email_error": email_error,
            "overall_status": "success" if email_ok else "partial"
        })
        
        # Update MySQL lead_event_logs if table exists
        try:
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE lead_event_logs 
                SET email_status = %s, email_error = %s, overall_status = %s 
                WHERE log_id = %s
                """,
                (email_status, email_error, "success" if email_ok else "partial", log_id)
            )
            conn.commit()
            cur.close()
            conn.close()
        except Exception:
            pass
    except Exception as e:
        print(f"[LeadEmail] Background email task exception for {log_id}: {e}")

# Innrly Portal Sync Configurations (https://ob.innrly.com)
INNRLY_PORTAL_BASE_URL = os.environ.get("INNRLY_PORTAL_BASE_URL", "https://ob.innrly.com")
INNRLY_PORTAL_EMAIL = os.environ.get("INNRLY_PORTAL_EMAIL", "jdoe@innrly.com")
INNRLY_PORTAL_PASSWORD = os.environ.get("INNRLY_PORTAL_PASSWORD", "InnrlyAdmin#2026")
INNRLY_PORTAL_SYNC_ENABLED = os.environ.get("INNRLY_PORTAL_SYNC_ENABLED", "true").lower() == "true"

def process_portal_onboarding_sync(
    log_id: str,
    company_data: dict,
    properties_data: list,
    users_data: list
) -> dict:
    """
    Synchronizes an onboarding application to https://ob.innrly.com using InnrlyPortalClient.
    Updates the disk log with the sync status.
    """
    if not INNRLY_PORTAL_SYNC_ENABLED:
        msg = "Portal sync is disabled via INNRLY_PORTAL_SYNC_ENABLED=false."
        print(f"[Portal Sync] Skipped for {log_id}: {msg}")
        return {"success": False, "skipped": True, "reason": msg}

    if not INNRLY_PORTAL_EMAIL or not INNRLY_PORTAL_PASSWORD:
        msg = "Portal credentials missing (set INNRLY_PORTAL_EMAIL & INNRLY_PORTAL_PASSWORD in .env)."
        print(f"[Portal Sync] Skipped for {log_id}: {msg}")
        return {"success": False, "skipped": True, "reason": msg}

    try:
        from innrly_portal_sync import InnrlyPortalClient
        client = InnrlyPortalClient(
            base_url=INNRLY_PORTAL_BASE_URL,
            email=INNRLY_PORTAL_EMAIL,
            password=INNRLY_PORTAL_PASSWORD
        )
        report = client.sync_onboarding(
            company_details=company_data,
            properties_list=properties_data,
            users_list=users_data
        )
        
        # Record sync report in disk log
        portal_update = {
            "portal_sync": {
                "synced_at": datetime.utcnow().isoformat(),
                "success": report.get("success", False),
                "client_id": report.get("client_id"),
                "created_hotels": report.get("created_hotels", []),
                "created_users": report.get("created_users", []),
                "updated_users": report.get("updated_users", []),
                "errors": report.get("errors", [])
            }
        }
        update_disk_log(log_id, portal_update)
        try:
            db_conn = get_db_connection()
            db_cur = db_conn.cursor(dictionary=True)
            db_cur.execute("SELECT db_details FROM lead_event_logs WHERE log_id = %s", (log_id,))
            row = db_cur.fetchone()
            if row:
                details = row.get("db_details")
                if isinstance(details, str):
                    try:
                        details = json.loads(details)
                    except Exception:
                        details = {}
                elif not isinstance(details, dict):
                    details = {}
                details["portal_sync"] = portal_update["portal_sync"]
                db_cur.execute("UPDATE lead_event_logs SET db_details = %s WHERE log_id = %s", (json.dumps(details), log_id))
                db_conn.commit()
            db_cur.close()
            db_conn.close()
        except Exception as e:
            print(f"[LeadLogger] Could not update MySQL db_details with portal sync: {e}")
            
        print(f"[Portal Sync] Log ID {log_id} sync completed: success={report.get('success')}")
        return report
    except Exception as e:
        err_str = f"Portal sync error for {log_id}: {e}"
        print(f"[Portal Sync Error] {err_str}")
        err_sync = {"portal_sync": {"success": False, "error": str(e)}}
        update_disk_log(log_id, err_sync)
        try:
            db_conn = get_db_connection()
            db_cur = db_conn.cursor(dictionary=True)
            db_cur.execute("SELECT db_details FROM lead_event_logs WHERE log_id = %s", (log_id,))
            row = db_cur.fetchone()
            if row:
                details = row.get("db_details")
                if isinstance(details, str):
                    try:
                        details = json.loads(details)
                    except Exception:
                        details = {}
                elif not isinstance(details, dict):
                    details = {}
                details["portal_sync"] = err_sync["portal_sync"]
                db_cur.execute("UPDATE lead_event_logs SET db_details = %s WHERE log_id = %s", (json.dumps(details), log_id))
                db_conn.commit()
            db_cur.close()
            db_conn.close()
        except Exception:
            pass
        return {"success": False, "error": str(e)}

# Pydantic schemas for request validation

class LoginRequest(BaseModel):
    username: str
    password: str

class OnboardingUser(BaseModel):
    name: str
    email: str
    phone: str

class OnboardingProperty(BaseModel):
    propertyName: str
    propertyCode: str
    address: str
    rooms: int
    managerName: str
    managerEmail: str
    managerMobile: str
    pms: str
    pmsOther: Optional[str] = None
    brand: str
    contactPerson: str

class CompanyDetails(BaseModel):
    decisionMaker: str
    companyName: str
    authorizedPerson: str
    email: str
    address: str
    state: str
    city: str
    zip: str
    mobile: str
    work: str

class LeadPayload(BaseModel):
    source: Optional[str] = "contact"
    name: Optional[str] = None
    email: Optional[str] = None  # Optional since onboarding has its own email
    work_email: Optional[str] = None
    workEmail: Optional[str] = None
    contactEmail: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    phone: Optional[str] = None
    properties: Optional[str] = None
    pms: Optional[str] = None
    message: Optional[str] = None
    subSource: Optional[str] = None  # matches frontend 'subSource' camelCase
    kind: Optional[str] = None
    submittedAt: Optional[str] = None
    
    # Anti-spam & reCAPTCHA fields
    recaptcha_token: Optional[str] = None
    bot_field: Optional[str] = None
    honeypot: Optional[str] = None
    website_url: Optional[str] = None
    company_website: Optional[str] = None
    
    # Structured onboarding fields
    companyDetails: Optional[CompanyDetails] = None
    users: Optional[List[OnboardingUser]] = None
    propertiesList: Optional[List[OnboardingProperty]] = None
    agree: Optional[bool] = None

class UpdateContactLeadPayload(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    properties: Optional[str] = None
    message: Optional[str] = None

class UpdateTrialLeadPayload(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    phone: Optional[str] = None
    properties: Optional[str] = None
    pms: Optional[str] = None

class UpdateOnboardingCompanyPayload(BaseModel):
    company_name: Optional[str] = None
    authorized_person: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip: Optional[str] = None
    mobile: Optional[str] = None
    work_phone: Optional[str] = None
    decision_maker: Optional[str] = None

class SeoSettingsPayload(BaseModel):
    page_path: str
    title: Optional[str] = None
    description: Optional[str] = None
    keywords: Optional[str] = None
    og_title: Optional[str] = None
    og_description: Optional[str] = None
    og_image: Optional[str] = None
    in_sitemap: Optional[bool] = True
    changefreq: Optional[str] = "monthly"
    priority: Optional[Union[str, float]] = "0.8"

class SiteScriptsPayload(BaseModel):
    ga4_id: Optional[str] = None
    gtm_id: Optional[str] = None
    header_tags: Optional[str] = None
    footer_tags: Optional[str] = None
    is_active: bool = True

class SiteSettingPayload(BaseModel):
    key: Optional[str] = "robots_txt"
    value: Optional[str] = None
    content: Optional[str] = None

class BlogPostPayload(BaseModel):
    id: Optional[int] = None
    title: str
    meta_title: Optional[str] = None
    slug: str
    content: str
    summary: Optional[str] = None
    meta_description: Optional[str] = None
    author: Optional[str] = "The Innrly Team"
    category_id: Optional[int] = None
    featured_image: Optional[str] = None
    featured_image_alt: Optional[str] = None
    status: Optional[str] = "published"
    in_sitemap: Optional[bool] = True

class PmsIntegrationPayload(BaseModel):
    id: Optional[int] = None
    name: str
    initials: str
    hue: int
    domain: Optional[str] = None
    image_url: Optional[str] = None
    badge: Optional[str] = None
    to_url: Optional[str] = None

class IntegrationPayload(BaseModel):
    id: Optional[int] = None
    name: str
    initials: str
    category: str
    hue: int
    domain: Optional[str] = None
    image_url: Optional[str] = None
    badge: Optional[str] = None
    to_url: Optional[str] = None

class CreateUserPayload(BaseModel):
    name: str
    username: str
    email: Optional[str] = None
    password: str
    role: str = "normal_user"  # "super_admin" or "normal_user"
    permissions: List[str] = []
    status: str = "active"     # "active" or "inactive"

class UpdateUserPayload(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    permissions: Optional[List[str]] = None
    status: Optional[str] = None


@app.post("/admin/login")
@app.post("/admin/login/")
@app.post("/api/admin/login")
@app.post("/api/admin/login/")
async def admin_login(payload: LoginRequest):
    cleaned_username = payload.username.strip()
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, name, username, email, password_hash, role, permissions, status
            FROM admin_users
            WHERE username = %s
        """, (cleaned_username,))
        user = cursor.fetchone()

        # Fallback check for root admin if DB user not yet found
        if not user and cleaned_username == ADMIN_USERNAME and payload.password == ADMIN_PASSWORD:
            token = create_access_token(1, ADMIN_USERNAME, "super_admin", ["all"], name="Super Administrator")
            return {
                "token": token,
                "ok": True,
                "id": 1,
                "username": ADMIN_USERNAME,
                "name": "Super Administrator",
                "role": "super_admin",
                "permissions": ["all"]
            }

        if not user or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")

        if user["status"] != "active":
            raise HTTPException(status_code=403, detail="This account has been deactivated. Please contact an administrator.")

        # Parse permissions
        raw_perms = user.get("permissions")
        perms = []
        if isinstance(raw_perms, str):
            try:
                perms = json.loads(raw_perms)
            except Exception:
                perms = []
        elif isinstance(raw_perms, list):
            perms = raw_perms

        if user["role"] == "super_admin":
            perms = ["all"]

        # Update last_login_at timestamp
        cursor.execute("UPDATE admin_users SET last_login_at = %s WHERE id = %s", (datetime.utcnow(), user["id"]))
        connection.commit()

        token = create_access_token(
            user["id"],
            user["username"],
            user["role"],
            perms,
            name=user.get("name", user["username"])
        )
        return {
            "token": token,
            "ok": True,
            "id": user["id"],
            "username": user["username"],
            "name": user.get("name", user["username"]),
            "email": user.get("email"),
            "role": user["role"],
            "permissions": perms
        }
    finally:
        cursor.close()
        connection.close()


@app.get("/admin/verify")
@app.get("/admin/verify/")
@app.get("/api/admin/verify")
@app.get("/api/admin/verify/")
async def admin_verify(current_user: dict = Depends(get_current_user)):
    user_id = current_user.get("user_id")
    if user_id and user_id > 0:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id, name, username, email, role, permissions, status FROM admin_users WHERE id = %s", (user_id,))
            db_user = cursor.fetchone()
            if db_user:
                if db_user["status"] != "active":
                    raise HTTPException(status_code=403, detail="Account is deactivated")
                raw_perms = db_user.get("permissions")
                perms = []
                if isinstance(raw_perms, str):
                    try:
                        perms = json.loads(raw_perms)
                    except Exception:
                        perms = []
                elif isinstance(raw_perms, list):
                    perms = raw_perms
                if db_user["role"] == "super_admin":
                    perms = ["all"]
                return {
                    "ok": True,
                    "id": db_user["id"],
                    "username": db_user["username"],
                    "name": db_user.get("name", db_user["username"]),
                    "email": db_user.get("email"),
                    "role": db_user["role"],
                    "permissions": perms
                }
        finally:
            cursor.close()
            connection.close()

    return {
        "ok": True,
        "username": current_user.get("username", ADMIN_USERNAME),
        "name": current_user.get("name", "Administrator"),
        "role": current_user.get("role", "super_admin"),
        "permissions": current_user.get("permissions", ["all"])
    }


# ==================== USER MANAGEMENT API (SUPER ADMIN ONLY) ====================

@app.get("/admin/users")
@app.get("/admin/users/")
@app.get("/api/admin/users")
@app.get("/api/admin/users/")
@app.get("/users")
@app.get("/users/")
async def list_admin_users(super_admin: dict = Depends(require_super_admin)):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT id, name, username, email, role, permissions, status, last_login_at, created_at, updated_at
            FROM admin_users
            ORDER BY id ASC
        """)
        users = cursor.fetchall()
        for u in users:
            raw_perms = u.get("permissions")
            if isinstance(raw_perms, str):
                try:
                    u["permissions"] = json.loads(raw_perms)
                except Exception:
                    u["permissions"] = []
            elif not isinstance(raw_perms, list):
                u["permissions"] = []
            if u.get("created_at"):
                u["created_at"] = u["created_at"].isoformat()
            if u.get("updated_at"):
                u["updated_at"] = u["updated_at"].isoformat()
            if u.get("last_login_at"):
                u["last_login_at"] = u["last_login_at"].isoformat()
        return users
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()


@app.post("/admin/users")
@app.post("/admin/users/")
@app.post("/users")
@app.post("/users/")
async def create_admin_user(payload: CreateUserPayload, super_admin: dict = Depends(require_super_admin)):
    cleaned_username = payload.username.strip()
    if not cleaned_username:
        raise HTTPException(status_code=400, detail="Username is required")
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Full name is required")
    if not payload.password or len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # Check if username already exists
        cursor.execute("SELECT id FROM admin_users WHERE username = %s", (cleaned_username,))
        existing = cursor.fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Username '{cleaned_username}' is already taken")

        pwd_hash = hash_password(payload.password)
        role = "super_admin" if payload.role == "super_admin" else "normal_user"
        perms = ["all"] if role == "super_admin" else payload.permissions
        status = "inactive" if payload.status == "inactive" else "active"

        sql = """
            INSERT INTO admin_users (name, username, email, password_hash, role, permissions, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (
            payload.name.strip(),
            cleaned_username,
            payload.email.strip() if payload.email else None,
            pwd_hash,
            role,
            json.dumps(perms),
            status
        ))
        connection.commit()
        new_id = cursor.lastrowid
        return {
            "ok": True,
            "message": "User created successfully",
            "id": new_id,
            "username": cleaned_username
        }
    except HTTPException:
        raise
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()


@app.put("/admin/users/{user_id}")
@app.put("/admin/users/{user_id}/")
@app.put("/users/{user_id}")
@app.put("/users/{user_id}/")
async def update_admin_user(user_id: int, payload: UpdateUserPayload, super_admin: dict = Depends(require_super_admin)):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM admin_users WHERE id = %s", (user_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="User not found")

        # Safeguard: prevent super admin from disabling or demoting their own current account
        if super_admin.get("user_id") == user_id:
            if payload.status == "inactive":
                raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
            if payload.role == "normal_user":
                raise HTTPException(status_code=400, detail="You cannot revoke Super Admin role from yourself")

        updates = []
        values = []

        if payload.name is not None:
            updates.append("name = %s")
            values.append(payload.name.strip())

        if payload.email is not None:
            updates.append("email = %s")
            values.append(payload.email.strip() if payload.email else None)

        if payload.password and payload.password.strip():
            if len(payload.password.strip()) < 6:
                raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
            updates.append("password_hash = %s")
            values.append(hash_password(payload.password.strip()))

        if payload.role is not None:
            role = "super_admin" if payload.role == "super_admin" else "normal_user"
            updates.append("role = %s")
            values.append(role)

        if payload.permissions is not None:
            perms = ["all"] if (payload.role or existing["role"]) == "super_admin" else payload.permissions
            updates.append("permissions = %s")
            values.append(json.dumps(perms))

        if payload.status is not None:
            status = "inactive" if payload.status == "inactive" else "active"
            updates.append("status = %s")
            values.append(status)

        if not updates:
            return {"ok": True, "message": "No changes requested"}

        values.append(user_id)
        sql = f"UPDATE admin_users SET {', '.join(updates)} WHERE id = %s"
        cursor.execute(sql, tuple(values))
        connection.commit()

        return {"ok": True, "message": "User updated successfully", "id": user_id}
    except HTTPException:
        raise
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()


@app.delete("/admin/users/{user_id}")
@app.delete("/admin/users/{user_id}/")
@app.delete("/users/{user_id}")
@app.delete("/users/{user_id}/")
async def delete_admin_user(user_id: int, super_admin: dict = Depends(require_super_admin)):
    if super_admin.get("user_id") == user_id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id, role FROM admin_users WHERE id = %s", (user_id,))
        existing = cursor.fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="User not found")

        # Ensure at least one super admin remains
        if existing["role"] == "super_admin":
            cursor.execute("SELECT COUNT(*) as total FROM admin_users WHERE role = 'super_admin' AND status = 'active'")
            count_res = cursor.fetchone()
            if count_res and count_res["total"] <= 1:
                raise HTTPException(status_code=400, detail="Cannot delete the only remaining active Super Admin")

        cursor.execute("DELETE FROM admin_users WHERE id = %s", (user_id,))
        connection.commit()
        return {"ok": True, "message": "User deleted successfully"}
    except HTTPException:
        raise
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/")
@app.get("/health")
@app.get("/api/health")
async def health_check():
    return {"ok": True, "service": "Innrly API Server", "status": "running", "timestamp": datetime.utcnow().isoformat()}

@app.post("/leads")
@app.post("/leads/")
@app.post("/api/leads")
@app.post("/api/leads/")
async def create_lead(payload: LeadPayload, request: Request, background_tasks: BackgroundTasks):
    client_ip = get_real_client_ip(request)

    # 1. Rate Limiting (Cluster & multi-worker safe 5 submissions per minute per IP)
    is_rate_allowed = check_and_increment_rate_limit(client_ip, max_requests=5, window_seconds=60)
    if not is_rate_allowed:
        print(f"[Anti-Spam] Rate limit exceeded for IP {client_ip} (>5 submissions in 60s). Refusing.")
        raise HTTPException(
            status_code=429,
            detail="Too many lead submission requests. A maximum of 5 submissions per minute is allowed. Please wait before trying again."
        )

    # 2. Human Verification / reCAPTCHA Bot Protection Check
    captcha_valid, captcha_reason, captcha_score = verify_recaptcha_token(payload.recaptcha_token, client_ip)
    if not captcha_valid:
        print(f"[Anti-Spam] Rejected submission missing/invalid human verification ({captcha_reason}) from IP {client_ip}")
        raise HTTPException(
            status_code=400,
            detail=f"Human verification check failed: {captcha_reason}. Please reload the page and try again."
        )

    # 3. Honeypot Validation (Refuse outright with HTTP 400)
    if payload.bot_field or payload.honeypot or payload.website_url or payload.company_website:
        print(f"[Anti-Spam] Bot detected via honeypot field from IP {client_ip}. Refusing outright.")
        raise HTTPException(status_code=400, detail="Automated submission detected.")

    # 4. Content Spam & Phishing Keyword Detection (Refuse outright with HTTP 400)
    is_spam, spam_reason = detect_spam_content(payload)
    if is_spam:
        print(f"[Anti-Spam] Spam/Scam detected via content analysis ({spam_reason}) from IP {client_ip}. Refusing outright.")
        raise HTTPException(status_code=400, detail=f"Submission rejected: {spam_reason}")

    # 5. Generate unique Log ID and extract metadata
    log_id = f"LEAD-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3).upper()}"
    submitted_at_dt = datetime.utcnow()
    if payload.submittedAt:
        try:
            iso_str = payload.submittedAt.replace("Z", "")
            submitted_at_dt = datetime.fromisoformat(iso_str)
        except Exception:
            submitted_at_dt = datetime.utcnow()

    # Determine submitter details with safe defaults (never None for non-nullable DB columns)
    submitter_name = (payload.name or "").strip() or "Website Visitor"
    company_name = (payload.company or "").strip() or "N/A"
    lead_phone = (payload.phone or "").strip() or "N/A"
    lead_properties = (payload.properties or "").strip() or ""
    lead_role = (payload.role or "").strip() or ""
    lead_pms = (payload.pms or "").strip() or ""
    lead_message = (payload.message or "").strip() or ""
    lead_email = (payload.email or payload.work_email or payload.workEmail or payload.contactEmail or "").strip()

    if payload.source == "onboarding" and payload.companyDetails:
        c = payload.companyDetails
        company_name = (c.companyName or "").strip() or company_name
        submitter_name = (c.authorizedPerson or "").strip() or submitter_name
        lead_email = (c.email or "").strip() or lead_email
    elif payload.kind == "newsletter":
        submitter_name = "Subscriber"
        company_name = "Newsletter"
        lead_email = (payload.email or "").strip() or lead_email

    lead_email = lead_email or "unknown@innrly.com"

    # Reject test email addresses in production
    BLOCKED_TEST_EMAILS = {"x@x.com", "live.test@hilton.com", "test@test.com", "example@example.com"}
    if lead_email.lower() in BLOCKED_TEST_EMAILS:
        print(f"[Anti-Spam] Rejected test email address: {lead_email}")
        raise HTTPException(
            status_code=400,
            detail="Test email submissions (x@x.com / live.test@hilton.com) are blocked."
        )

    # Repeat / Rapid Submission Rate Limit per Email Address (max 2 submissions per 120s)
    email_key = f"email:{lead_email.lower()}"
    if not check_and_increment_rate_limit(email_key, max_requests=2, window_seconds=120):
        print(f"[Anti-Spam] Repeat submission rate limit exceeded for email: {lead_email}")
        raise HTTPException(
            status_code=429,
            detail="Too many submissions received for this email. Please wait 2 minutes before submitting again."
        )

    # Disposable / Burner Email Validation
    if is_disposable_email(lead_email):
        print(f"[Anti-Spam] Rejected disposable email address: {lead_email}")
        raise HTTPException(
            status_code=400,
            detail="Disposable or temporary email addresses are not permitted. Please use a valid business email."
        )

    if payload.source == "onboarding":
        if payload.companyDetails and is_disposable_email(payload.companyDetails.email):
            print(f"[Anti-Spam] Rejected disposable company email: {payload.companyDetails.email}")
            raise HTTPException(
                status_code=400,
                detail="Disposable or temporary email addresses are not permitted for company registration."
            )
        if payload.users:
            for u in payload.users:
                u_email = getattr(u, "email", None) or (u.get("email") if isinstance(u, dict) else None)
                if is_disposable_email(u_email):
                    print(f"[Anti-Spam] Rejected disposable onboarding user email: {u_email}")
                    raise HTTPException(
                        status_code=400,
                        detail=f"Disposable or temporary email address ({u_email}) is not permitted."
                    )

    # DNS / MX Record Domain Validation (Checks domain existence & mail exchanger config)
    mx_valid, mx_reason = has_valid_mx_record(lead_email)
    if not mx_valid:
        print(f"[Anti-Spam] Rejected invalid/nonexistent email domain ({lead_email}): {mx_reason}")
        raise HTTPException(
            status_code=400,
            detail="The email domain does not exist or cannot receive emails. Please check for typos or use a valid company email."
        )

    if payload.source == "onboarding":
        if payload.companyDetails:
            c_email = getattr(payload.companyDetails, "email", None) or (payload.companyDetails.get("email") if isinstance(payload.companyDetails, dict) else None)
            if c_email:
                c_mx_valid, c_mx_reason = has_valid_mx_record(c_email)
                if not c_mx_valid:
                    print(f"[Anti-Spam] Rejected invalid company email domain ({c_email}): {c_mx_reason}")
                    raise HTTPException(
                        status_code=400,
                        detail=f"The company email domain ({c_email}) does not exist or cannot receive emails."
                    )
        if payload.users:
            for u in payload.users:
                u_email = getattr(u, "email", None) or (u.get("email") if isinstance(u, dict) else None)
                if u_email:
                    u_mx_valid, u_mx_reason = has_valid_mx_record(u_email)
                    if not u_mx_valid:
                        print(f"[Anti-Spam] Rejected invalid user email domain ({u_email}): {u_mx_reason}")
                        raise HTTPException(
                            status_code=400,
                            detail=f"The user email domain ({u_email}) does not exist or cannot receive emails."
                        )

    raw_payload_dict = payload.dict()

    # 2. FAIL-SAFE DISK LOGGING (Write immediately BEFORE attempting DB)
    initial_disk_entry = {
        "log_id": log_id,
        "source": payload.source or payload.kind or "unknown",
        "submitter_name": submitter_name,
        "submitter_email": lead_email,
        "company_name": company_name,
        "overall_status": "failed",
        "db_status": "failed",
        "db_details": {"stage": "pre_db_write"},
        "email_status": "skipped",
        "email_error": None,
        "raw_payload": raw_payload_dict,
        "is_recovered": False,
        "recovered_at": None,
        "timestamp": datetime.utcnow().isoformat(),
        "client_ip": client_ip
    }
    append_disk_log(initial_disk_entry)

    db_status = "failed"
    db_details = {}
    email_status = "skipped"
    email_error = None
    overall_status = "failed"

    # 3. GRANULAR DATABASE EXECUTION
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if payload.kind == "newsletter":
            # Check for existing subscription by email or phone to reject duplicates
            try:
                phone_val = (payload.phone or "").strip()
                if phone_val:
                    cursor.execute(
                        "SELECT id FROM newsletter_subscribers WHERE email = %s OR (phone IS NOT NULL AND phone != '' AND phone = %s) LIMIT 1",
                        (lead_email, phone_val)
                    )
                else:
                    cursor.execute(
                        "SELECT id FROM newsletter_subscribers WHERE email = %s LIMIT 1",
                        (lead_email,)
                    )
                existing = cursor.fetchone()
                if existing:
                    print(f"[Anti-Spam] Duplicate newsletter registration attempt for email: {lead_email}, phone: {phone_val}")
                    raise HTTPException(
                        status_code=400,
                        detail="This email or phone number is already registered with us for newsletter."
                    )
                else:
                    cursor.execute(
                        "INSERT INTO newsletter_subscribers (email, phone, sub_source, submitted_at) VALUES (%s, %s, %s, %s)",
                        (lead_email, phone_val or None, payload.subSource or "website", submitted_at_dt)
                    )
                    connection.commit()
                    db_status = "success"
                    db_details = {"newsletter_saved": True, "id": cursor.lastrowid}
            except HTTPException:
                raise
            except Exception as n_err:
                db_status = "failed"
                db_details = {"error": str(n_err)}

        elif payload.source == "contact":
            try:
                cursor.execute(
                    """
                    INSERT INTO contact_leads (name, email, company, phone, properties, message, submitted_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (submitter_name, lead_email, company_name, lead_phone, lead_properties, lead_message, submitted_at_dt)
                )
                connection.commit()
                db_status = "success"
                db_details = {"contact_saved": True, "id": cursor.lastrowid}
            except Exception as c_err:
                db_status = "failed"
                db_details = {"error": str(c_err)}

        elif payload.source == "trial":
            try:
                cursor.execute(
                    """
                    INSERT INTO trial_leads (name, email, company, role, phone, properties, pms, submitted_at)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (submitter_name, lead_email, company_name, lead_role, lead_phone, lead_properties, lead_pms, submitted_at_dt)
                )
                connection.commit()
                db_status = "success"
                db_details = {"trial_saved": True, "id": cursor.lastrowid}
            except Exception as t_err:
                db_status = "failed"
                db_details = {"error": str(t_err)}

        elif payload.source == "onboarding":
            if not payload.companyDetails:
                db_status = "failed"
                db_details = {"error": "Missing companyDetails"}
            else:
                c = payload.companyDetails
                company_id = None
                company_saved = False
                company_error = None

                # Step A: Insert company
                try:
                    sql_company = """
                        INSERT INTO onboarding_companies (
                            company_name, authorized_person, email, address, state, city, zip, mobile, work_phone, decision_maker, submitted_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """
                    cursor.execute(sql_company, (
                        c.companyName, c.authorizedPerson, c.email, c.address, c.state, c.city, c.zip, c.mobile, c.work, c.decisionMaker, submitted_at_dt
                    ))
                    connection.commit()
                    company_id = cursor.lastrowid
                    company_saved = True
                except Exception as comp_err:
                    company_error = str(comp_err)

                if not company_saved:
                    db_status = "failed"
                    db_details = {"company_saved": False, "error": company_error}
                else:
                    # Step B: Insert child users with individual tracking
                    users_expected = len(payload.users or [])
                    users_saved = 0
                    users_errors = []
                    if payload.users:
                        for u in payload.users:
                            try:
                                cursor.execute(
                                    "INSERT INTO onboarding_users (company_id, name, email, phone) VALUES (%s, %s, %s, %s)",
                                    (company_id, u.name, u.email, u.phone)
                                )
                                connection.commit()
                                users_saved += 1
                            except Exception as u_err:
                                users_errors.append(f"User '{u.name}': {u_err}")

                    # Step C: Insert child properties with individual tracking
                    props_expected = len(payload.propertiesList or [])
                    props_saved = 0
                    props_errors = []
                    if payload.propertiesList:
                        for p in payload.propertiesList:
                            try:
                                cursor.execute(
                                    """
                                    INSERT INTO onboarding_properties (
                                        company_id, property_name, property_code, address, rooms, brand, pms, pms_other, contact_person, manager_name, manager_email, manager_mobile
                                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                                    """,
                                    (company_id, p.propertyName, p.propertyCode, p.address, p.rooms, p.brand, p.pms, p.pmsOther, p.contactPerson, p.managerName, p.managerEmail, p.managerMobile)
                                )
                                connection.commit()
                                props_saved += 1
                            except Exception as p_err:
                                props_errors.append(f"Property '{p.propertyName}': {p_err}")

                    is_complete = (users_saved == users_expected) and (props_saved == props_expected) and not users_errors and not props_errors
                    db_status = "success" if is_complete else "partial"
                    db_details = {
                        "company_saved": True,
                        "company_id": company_id,
                        "users_saved": users_saved,
                        "users_expected": users_expected,
                        "users_errors": users_errors,
                        "props_saved": props_saved,
                        "props_expected": props_expected,
                        "props_errors": props_errors
                    }
        else:
            db_status = "failed"
            db_details = {"error": "Unknown source"}

    except HTTPException:
        raise
    except Exception as db_ex:
        db_status = "failed"
        db_details = {"error": f"Database connection or execution failed: {db_ex}"}
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if connection and connection.is_connected():
            try:
                connection.close()
            except Exception:
                pass

    # 4. EMAIL DISPATCH EXECUTION (Offloaded to background tasks for instant <50ms response)
    if db_status == "success" or (db_status == "partial" and payload.source == "onboarding"):
        background_tasks.add_task(dispatch_lead_emails_background, raw_payload_dict, log_id)
        email_status = "queued"
        overall_status = "success"
    elif db_status == "duplicate":
        email_status = "skipped"
        email_error = "Duplicate subscription - notification email skipped"
        overall_status = "duplicate"
    else:
        email_status = "skipped"
        email_error = "Skipped because database insertion failed"
        overall_status = "failed"

    # 5. PERSIST TO MYSQL LEAD_EVENT_LOGS & UPDATE DISK LOG
    final_log_entry = {
        "log_id": log_id,
        "source": payload.source or payload.kind or "unknown",
        "submitter_name": submitter_name,
        "submitter_email": lead_email,
        "company_name": company_name,
        "overall_status": overall_status,
        "db_status": db_status,
        "db_details": db_details,
        "email_status": email_status,
        "email_error": email_error,
        "raw_payload": raw_payload_dict,
        "is_recovered": False,
        "recovered_at": None,
        "timestamp": datetime.utcnow().isoformat(),
        "client_ip": client_ip
    }
    update_disk_log(log_id, final_log_entry)

    try:
        db_conn = get_db_connection()
        db_cur = db_conn.cursor()
        sql_log = """
            INSERT INTO lead_event_logs (
                log_id, source, submitter_name, submitter_email, company_name,
                overall_status, db_status, db_details, email_status, email_error,
                raw_payload, is_recovered, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, %s)
            ON DUPLICATE KEY UPDATE
                overall_status = VALUES(overall_status),
                db_status = VALUES(db_status),
                db_details = VALUES(db_details),
                email_status = VALUES(email_status),
                email_error = VALUES(email_error)
        """
        db_cur.execute(sql_log, (
            log_id,
            payload.source or payload.kind or "unknown",
            submitter_name,
            lead_email,
            company_name,
            overall_status,
            db_status,
            json.dumps(db_details),
            email_status,
            email_error,
            json.dumps(raw_payload_dict),
            datetime.utcnow()
        ))
        db_conn.commit()
        db_cur.close()
        db_conn.close()
    except Exception as log_db_err:
        print(f"[LeadLogger] Could not record lead_event_logs in MySQL (disk log remains intact): {log_db_err}")

    # 7. ASYNC PORTAL ONBOARDING SYNCHRONIZATION (https://ob.innrly.com)
    if payload.source == "onboarding" and payload.companyDetails:
        c_dict = payload.companyDetails.dict()
        props_dict = [p.dict() for p in (payload.propertiesList or [])]
        users_dict = [u.dict() for u in (payload.users or [])]
        background_tasks.add_task(
            process_portal_onboarding_sync,
            log_id,
            c_dict,
            props_dict,
            users_dict
        )

    if db_status == "failed":
        err_detail = db_details.get("error", "Database execution error")
        print(f"[LeadSubmission] Internal DB error: {err_detail}")
        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your submission. Please try again or contact us directly at contact@innrly.com."
        )

    if db_status == "duplicate":
        return {
            "ok": True,
            "message": "You are already subscribed to the newsletter.",
            "duplicate": True,
            "log_id": log_id,
            "status": "duplicate",
            "db_status": "duplicate",
            "email_status": "skipped"
        }

    return {
        "ok": True,
        "message": "Lead captured successfully",
        "log_id": log_id,
        "status": overall_status,
        "db_status": db_status,
        "email_status": email_status
    }

# ==================== LEAD AUDIT LOGS & RECOVERY APIS ====================

@app.get("/leads/logs")
@app.get("/leads/logs/")
@app.get("/api/leads/logs")
@app.get("/api/leads/logs/")
@app.get("/admin/leads/logs")
@app.get("/admin/leads/logs/")
async def list_lead_logs(
    status: Optional[str] = "all",
    module: Optional[str] = "all",
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    current_user: dict = Depends(get_current_user)
):
    logs = []
    total = 0
    stats = {"total": 0, "success": 0, "partial": 0, "failed": 0, "recovered": 0}

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # 1. Compute aggregate statistics
        cursor.execute("SELECT overall_status, is_recovered, COUNT(*) as cnt FROM lead_event_logs GROUP BY overall_status, is_recovered")
        stat_rows = cursor.fetchall()
        for r in stat_rows:
            cnt = r["cnt"]
            st = r["overall_status"]
            stats["total"] += cnt
            if st in stats:
                stats[st] += cnt
            if r.get("is_recovered"):
                stats["recovered"] += cnt

        # 2. Build filtered query
        query = "SELECT * FROM lead_event_logs WHERE 1=1"
        params = []

        if status and status != "all":
            query += " AND overall_status = %s"
            params.append(status)

        if module and module != "all":
            query += " AND source = %s"
            params.append(module)

        if search and search.strip():
            s = f"%{search.strip()}%"
            query += " AND (log_id LIKE %s OR submitter_name LIKE %s OR submitter_email LIKE %s OR company_name LIKE %s)"
            params.extend([s, s, s, s])

        count_query = f"SELECT COUNT(*) as total FROM ({query}) as sub"
        cursor.execute(count_query, tuple(params))
        total_res = cursor.fetchone()
        total = total_res["total"] if total_res else 0

        # Pagination
        query += " ORDER BY created_at DESC LIMIT %s OFFSET %s"
        offset = max(0, (page - 1) * limit)
        params.extend([limit, offset])
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        for r in rows:
            if r.get("created_at"):
                r["created_at"] = r["created_at"].isoformat()
            if r.get("recovered_at"):
                r["recovered_at"] = r["recovered_at"].isoformat()
            if isinstance(r.get("db_details"), str):
                try:
                    r["db_details"] = json.loads(r["db_details"])
                except Exception:
                    pass
            if isinstance(r.get("raw_payload"), str):
                try:
                    r["raw_payload"] = json.loads(r["raw_payload"])
                except Exception:
                    pass
            if isinstance(r.get("db_details"), dict) and "portal_sync" in r["db_details"]:
                r["portal_sync"] = r["db_details"]["portal_sync"]
            logs.append(r)

        cursor.close()
        connection.close()

    except Exception as e:
        print(f"[LeadLogger] Database query failed, reading directly from disk logs: {e}")
        all_disk = read_all_disk_logs()
        stats = {"total": len(all_disk), "success": 0, "partial": 0, "failed": 0, "recovered": 0}
        for d in all_disk:
            st = d.get("overall_status", "failed")
            if st in stats:
                stats[st] += 1
            if d.get("is_recovered"):
                stats["recovered"] += 1

        filtered = all_disk
        if status and status != "all":
            filtered = [d for d in filtered if d.get("overall_status") == status]
        if module and module != "all":
            filtered = [d for d in filtered if d.get("source") == module]
        if search and search.strip():
            s_low = search.strip().lower()
            filtered = [
                d for d in filtered
                if s_low in (d.get("log_id") or "").lower()
                or s_low in (d.get("submitter_name") or "").lower()
                or s_low in (d.get("submitter_email") or "").lower()
                or s_low in (d.get("company_name") or "").lower()
            ]

        total = len(filtered)
        start_idx = max(0, (page - 1) * limit)
        end_idx = start_idx + limit
        logs = filtered[start_idx:end_idx]

    return {
        "logs": logs,
        "total": total,
        "page": page,
        "limit": limit,
        "stats": stats
    }

@app.get("/leads/logs/stats")
@app.get("/leads/logs/stats/")
@app.get("/api/leads/logs/stats")
@app.get("/api/leads/logs/stats/")
async def get_lead_log_stats():
    stats = {"total": 0, "success": 0, "partial": 0, "failed": 0, "recovered": 0}
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT overall_status, is_recovered, COUNT(*) as cnt FROM lead_event_logs GROUP BY overall_status, is_recovered")
        stat_rows = cursor.fetchall()
        for r in stat_rows:
            cnt = r["cnt"]
            st = r["overall_status"]
            stats["total"] += cnt
            if st in stats:
                stats[st] += cnt
            if r.get("is_recovered"):
                stats["recovered"] += cnt
        cursor.close()
        connection.close()
    except Exception:
        all_disk = read_all_disk_logs()
        stats["total"] = len(all_disk)
        for d in all_disk:
            st = d.get("overall_status", "failed")
            if st in stats:
                stats[st] += 1
            if d.get("is_recovered"):
                stats["recovered"] += 1
    return stats

@app.post("/leads/logs/{log_id}/recover")
@app.post("/leads/logs/{log_id}/recover/")
@app.post("/api/leads/logs/{log_id}/recover")
@app.post("/api/leads/logs/{log_id}/recover/")
async def recover_lead_data(
    log_id: str,
    current_user: dict = Depends(get_current_user)
):
    log_entry = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM lead_event_logs WHERE log_id = %s", (log_id,))
        log_entry = cursor.fetchone()
        cursor.close()
        connection.close()
    except Exception as e:
        print(f"DB lookup failed for {log_id}: {e}")

    if not log_entry:
        disk_logs = read_all_disk_logs()
        for d in disk_logs:
            if d.get("log_id") == log_id:
                log_entry = d
                break

    if not log_entry:
        raise HTTPException(status_code=404, detail=f"Log entry '{log_id}' not found")

    raw_payload = log_entry.get("raw_payload")
    if isinstance(raw_payload, str):
        try:
            raw_payload = json.loads(raw_payload)
        except Exception:
            raw_payload = {}
    elif not isinstance(raw_payload, dict):
        raw_payload = {}

    source = log_entry.get("source") or raw_payload.get("source") or "contact"
    kind = raw_payload.get("kind")

    lead_obj = LeadPayload(**raw_payload)
    submitted_at_dt = datetime.utcnow()
    if lead_obj.submittedAt:
        try:
            submitted_at_dt = datetime.fromisoformat(lead_obj.submittedAt.replace("Z", ""))
        except Exception:
            pass

    lead_email = lead_obj.email or lead_obj.work_email or lead_obj.workEmail or lead_obj.contactEmail or (lead_obj.companyDetails.email if lead_obj.companyDetails else None) or "unknown@innrly.com"
    rec_name = (lead_obj.name or "").strip() or "Website Visitor"
    rec_company = (lead_obj.company or "").strip() or "N/A"
    rec_phone = (lead_obj.phone or "").strip() or "N/A"
    rec_properties = (lead_obj.properties or "").strip() or ""
    rec_message = (lead_obj.message or "").strip() or ""
    rec_role = (lead_obj.role or "").strip() or ""
    rec_pms = (lead_obj.pms or "").strip() or ""

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    db_details = {}

    try:
        if kind == "newsletter":
            cursor.execute("SELECT id FROM newsletter_subscribers WHERE email = %s", (lead_email,))
            existing = cursor.fetchone()
            if not existing:
                cursor.execute(
                    "INSERT INTO newsletter_subscribers (email, sub_source, submitted_at) VALUES (%s, %s, %s)",
                    (lead_email, lead_obj.subSource, submitted_at_dt)
                )
                connection.commit()
            db_details = {"recovered": True, "type": "newsletter"}

        elif source == "contact":
            cursor.execute(
                """
                INSERT INTO contact_leads (name, email, company, phone, properties, message, submitted_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (rec_name, lead_email, rec_company, rec_phone, rec_properties, rec_message, submitted_at_dt)
            )
            connection.commit()
            db_details = {"recovered": True, "lead_id": cursor.lastrowid}

        elif source == "trial":
            cursor.execute(
                """
                INSERT INTO trial_leads (name, email, company, role, phone, properties, pms, submitted_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (rec_name, lead_email, rec_company, rec_role, rec_phone, rec_properties, rec_pms, submitted_at_dt)
            )
            connection.commit()
            db_details = {"recovered": True, "lead_id": cursor.lastrowid}

        elif source == "onboarding":
            c = lead_obj.companyDetails
            if not c:
                raise HTTPException(status_code=400, detail="Missing companyDetails in raw payload")

            company_id = None
            raw_details = log_entry.get("db_details")
            if isinstance(raw_details, str):
                try:
                    raw_details = json.loads(raw_details)
                except Exception:
                    raw_details = {}
            if isinstance(raw_details, dict) and raw_details.get("company_id"):
                company_id = raw_details.get("company_id")

            if not company_id:
                cursor.execute("SELECT id FROM onboarding_companies WHERE email = %s AND company_name = %s ORDER BY id DESC LIMIT 1", (c.email, c.companyName))
                found_comp = cursor.fetchone()
                if found_comp:
                    company_id = found_comp["id"]

            if not company_id:
                cursor.execute("""
                    INSERT INTO onboarding_companies (
                        company_name, authorized_person, email, address, state, city, zip, mobile, work_phone, decision_maker, submitted_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (c.companyName, c.authorizedPerson, c.email, c.address, c.state, c.city, c.zip, c.mobile, c.work, c.decisionMaker, submitted_at_dt))
                connection.commit()
                company_id = cursor.lastrowid

            users_saved = 0
            if lead_obj.users:
                for u in lead_obj.users:
                    cursor.execute("SELECT id FROM onboarding_users WHERE company_id = %s AND email = %s", (company_id, u.email))
                    if not cursor.fetchone():
                        cursor.execute("INSERT INTO onboarding_users (company_id, name, email, phone) VALUES (%s, %s, %s, %s)", (company_id, u.name, u.email, u.phone))
                        users_saved += 1
                connection.commit()

            props_saved = 0
            if lead_obj.propertiesList:
                for p in lead_obj.propertiesList:
                    cursor.execute("SELECT id FROM onboarding_properties WHERE company_id = %s AND property_code = %s", (company_id, p.propertyCode))
                    if not cursor.fetchone():
                        cursor.execute("""
                            INSERT INTO onboarding_properties (
                                company_id, property_name, property_code, address, rooms, brand, pms, pms_other, contact_person, manager_name, manager_email, manager_mobile
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (company_id, p.propertyName, p.propertyCode, p.address, p.rooms, p.brand, p.pms, p.pmsOther, p.contactPerson, p.managerName, p.managerEmail, p.managerMobile))
                        props_saved += 1
                connection.commit()

            db_details = {
                "recovered": True,
                "company_id": company_id,
                "users_recovered": users_saved,
                "props_recovered": props_saved
            }

        rec_time = datetime.utcnow()
        cursor.execute("""
            UPDATE lead_event_logs 
            SET overall_status = 'success', db_status = 'success', is_recovered = 1, recovered_at = %s, db_details = %s
            WHERE log_id = %s
        """, (rec_time, json.dumps(db_details), log_id))
        connection.commit()

        update_disk_log(log_id, {
            "overall_status": "success",
            "db_status": "success",
            "is_recovered": True,
            "recovered_at": rec_time.isoformat(),
            "db_details": db_details
        })

        return {
            "ok": True,
            "message": f"Successfully recovered and synchronized data for lead {log_id}",
            "log_id": log_id,
            "details": db_details
        }
    except Exception as e:
        connection.rollback()
        raise HTTPException(status_code=500, detail=f"Recovery failed: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/leads/logs/{log_id}/resend-email")
@app.post("/leads/logs/{log_id}/resend-email/")
@app.post("/api/leads/logs/{log_id}/resend-email")
@app.post("/api/leads/logs/{log_id}/resend-email/")
async def resend_lead_email(
    log_id: str,
    current_user: dict = Depends(get_current_user)
):
    log_entry = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM lead_event_logs WHERE log_id = %s", (log_id,))
        log_entry = cursor.fetchone()
        cursor.close()
        connection.close()
    except Exception:
        pass

    if not log_entry:
        disk_logs = read_all_disk_logs()
        for d in disk_logs:
            if d.get("log_id") == log_id:
                log_entry = d
                break

    if not log_entry:
        raise HTTPException(status_code=404, detail=f"Log entry '{log_id}' not found")

    raw_payload = log_entry.get("raw_payload")
    if isinstance(raw_payload, str):
        try:
            raw_payload = json.loads(raw_payload)
        except Exception:
            raw_payload = {}

    lead_obj = LeadPayload(**raw_payload)
    ok, err = trigger_lead_emails(lead_obj)

    email_status = "success" if ok else "failed"
    email_error = None if ok else err

    db_status = log_entry.get("db_status", "success")
    overall_status = "success" if (db_status == "success" and ok) else log_entry.get("overall_status")
    if not ok and overall_status == "success":
        overall_status = "partial"

    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE lead_event_logs 
            SET email_status = %s, email_error = %s, overall_status = %s
            WHERE log_id = %s
        """, (email_status, email_error, overall_status, log_id))
        connection.commit()
        cursor.close()
        connection.close()
    except Exception as e:
        print(f"Error updating event log email status: {e}")

    update_disk_log(log_id, {
        "email_status": email_status,
        "email_error": email_error,
        "overall_status": overall_status
    })

    if not ok:
        raise HTTPException(status_code=500, detail=f"Email delivery failed: {err}")

    return {"ok": True, "message": "Confirmation and notification emails sent successfully"}

@app.get("/leads/logs/download")
@app.get("/leads/logs/download/")
@app.get("/api/leads/logs/download")
@app.get("/api/leads/logs/download/")
async def download_lead_logs(current_user: dict = Depends(get_current_user)):
    ensure_lead_logs_dir()
    import glob
    all_lines = []
    for filepath in sorted(glob.glob(os.path.join(LEAD_LOGS_DIR, "leads-*.jsonl")), reverse=True):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    all_lines.append(content)
        except Exception:
            pass
    combined = "\n".join(all_lines)
    return Response(
        content=combined,
        media_type="application/x-jsonlines",
        headers={
            "Content-Disposition": f'attachment; filename="innrly_lead_audit_logs_{datetime.utcnow().strftime("%Y%m%d")}.jsonl"'
        }
    )

@app.delete("/leads/logs/{log_id}")
@app.delete("/leads/logs/{log_id}/")
@app.delete("/api/leads/logs/{log_id}")
@app.delete("/api/leads/logs/{log_id}/")
@app.delete("/admin/leads/logs/{log_id}")
@app.delete("/admin/leads/logs/{log_id}/")
async def delete_lead_log(log_id: str, current_user: dict = Depends(get_current_user)):
    deleted_db = 0
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM lead_event_logs WHERE log_id = %s OR log_id LIKE %s", (log_id, f"{log_id}%"))
        conn.commit()
        deleted_db = cur.rowcount
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[LeadLogger] Could not delete from DB: {e}")

    deleted_disk = delete_disk_log_by_id(log_id)
    return {
        "ok": True,
        "message": f"Deleted log '{log_id}' (DB records: {deleted_db}, Disk records: {deleted_disk})"
    }

@app.post("/leads/logs/{log_id}/sync-portal")
@app.post("/leads/logs/{log_id}/sync-portal/")
@app.post("/api/leads/logs/{log_id}/sync-portal")
@app.post("/api/leads/logs/{log_id}/sync-portal/")
async def sync_lead_to_portal(
    log_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Manually triggers or retries synchronization of an onboarding lead to https://ob.innrly.com
    """
    disk_logs = read_all_disk_logs()
    target_entry = None
    for d in disk_logs:
        if d.get("log_id") == log_id:
            target_entry = d
            break

    if not target_entry:
        raise HTTPException(status_code=404, detail=f"Log entry '{log_id}' not found")

    raw = target_entry.get("raw_payload", {})
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except Exception:
            raw = {}

    if raw.get("source") != "onboarding":
        raise HTTPException(status_code=400, detail="Only onboarding leads can be synced to the Innrly Portal.")

    c_dict = raw.get("companyDetails") or {}
    props_dict = raw.get("propertiesList") or []
    users_dict = raw.get("users") or []

    report = process_portal_onboarding_sync(log_id, c_dict, props_dict, users_dict)
    return {
        "ok": report.get("success", False),
        "log_id": log_id,
        "portal_report": report
    }

@app.get("/portal/status")
@app.get("/portal/status/")
@app.get("/api/portal/status")
@app.get("/api/portal/status/")
async def check_portal_status(current_user: dict = Depends(get_current_user)):
    """
    Checks connection status and authentication to https://ob.innrly.com
    """
    from innrly_portal_sync import InnrlyPortalClient
    if not INNRLY_PORTAL_EMAIL or not INNRLY_PORTAL_PASSWORD:
        return {
            "configured": False,
            "base_url": INNRLY_PORTAL_BASE_URL,
            "message": "Portal credentials (INNRLY_PORTAL_EMAIL, INNRLY_PORTAL_PASSWORD) are not set in environment."
        }

    client = InnrlyPortalClient(
        base_url=INNRLY_PORTAL_BASE_URL,
        email=INNRLY_PORTAL_EMAIL,
        password=INNRLY_PORTAL_PASSWORD
    )
    auth_ok = client.login()
    client_count = 0
    if auth_ok:
        try:
            clients = client.get_table("clients")
            client_count = len(clients)
        except Exception:
            pass

    return {
        "configured": True,
        "base_url": INNRLY_PORTAL_BASE_URL,
        "authenticated": auth_ok,
        "existing_clients_count": client_count
    }

@app.get("/portal/logs")
@app.get("/portal/logs/")
@app.get("/api/portal/logs")
@app.get("/api/portal/logs/")
@app.get("/admin/portal/logs")
@app.get("/admin/portal/logs/")
async def get_portal_logs_endpoint(
    lines: int = 200,
    current_user: dict = Depends(get_current_user)
):
    """
    Returns recent Innrly Portal API communication logs.
    """
    from innrly_portal_sync import get_recent_portal_logs
    return {
        "ok": True,
        "logs": get_recent_portal_logs(max_lines=lines)
    }

@app.get("/portal/logs/download")
@app.get("/portal/logs/download/")
@app.get("/api/portal/logs/download")
@app.get("/api/portal/logs/download/")
@app.get("/admin/portal/logs/download")
@app.get("/admin/portal/logs/download/")
async def download_portal_logs(current_user: dict = Depends(get_current_user)):
    """
    Downloads the portal sync log file.
    """
    from fastapi.responses import FileResponse
    portal_log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "portal")
    latest_file = os.path.join(portal_log_dir, "portal_sync_latest.log")
    if not os.path.exists(latest_file):
        today_str = time.strftime("%Y-%m-%d")
        latest_file = os.path.join(portal_log_dir, f"portal_sync-{today_str}.log")
    
    if not os.path.exists(latest_file):
        raise HTTPException(status_code=404, detail="No portal logs found on server.")
    
    return FileResponse(
        latest_file,
        media_type="text/plain",
        filename=f"portal_sync_log_{time.strftime('%Y%m%d_%H%M%S')}.txt"
    )

@app.get("/leads")
@app.get("/leads/")
@app.get("/api/leads")
@app.get("/api/leads/")
async def list_leads(current_user: dict = Depends(get_current_user)):
    """Utility endpoint to read stored leads filtered by user permissions"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        leads_data = {
            "contacts": [],
            "trials": [],
            "newsletters": [],
            "onboarding": [],
            "onboarding_users": [],
            "onboarding_properties": []
        }

        is_super = current_user.get("role") == "super_admin"
        perms = current_user.get("permissions", [])

        if is_super or "all" in perms or "contact_inquiries" in perms:
            cursor.execute("SELECT * FROM contact_leads ORDER BY created_at DESC")
            leads_data["contacts"] = cursor.fetchall()
            
        if is_super or "all" in perms or "free_trials" in perms:
            cursor.execute("SELECT * FROM trial_leads ORDER BY created_at DESC")
            leads_data["trials"] = cursor.fetchall()
            
        if is_super or "all" in perms or "newsletter_list" in perms:
            cursor.execute("SELECT * FROM newsletter_subscribers ORDER BY created_at DESC")
            leads_data["newsletters"] = cursor.fetchall()
            
        if is_super or "all" in perms or "onboardings" in perms:
            cursor.execute("SELECT * FROM onboarding_companies ORDER BY created_at DESC")
            leads_data["onboarding"] = cursor.fetchall()
            
            cursor.execute("SELECT * FROM onboarding_users")
            leads_data["onboarding_users"] = cursor.fetchall()
            
            cursor.execute("SELECT * FROM onboarding_properties")
            leads_data["onboarding_properties"] = cursor.fetchall()
            
        return leads_data
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve leads: {e}")
    finally:
        cursor.close()
        connection.close()

# ==================== LEAD & ONBOARDING MANAGEMENT APIS ====================

# --- Contact Inquiries ---
@app.put("/leads/contacts/{lead_id}")
@app.put("/leads/contacts/{lead_id}/")
@app.put("/api/leads/contacts/{lead_id}")
@app.put("/api/leads/contacts/{lead_id}/")
async def update_contact_lead(
    lead_id: int, 
    payload: UpdateContactLeadPayload, 
    current_user: dict = Depends(require_permission("contact_inquiries"))
):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM contact_leads WHERE id = %s", (lead_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Contact lead not found")
        
        updates = []
        values = []
        for field, value in payload.dict(exclude_unset=True).items():
            if value is not None:
                updates.append(f"{field} = %s")
                values.append(value)
        
        if updates:
            values.append(lead_id)
            sql = f"UPDATE contact_leads SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(sql, tuple(values))
            connection.commit()
            
        return {"ok": True, "message": "Contact lead updated successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/leads/contacts/{lead_id}")
@app.delete("/leads/contacts/{lead_id}/")
@app.delete("/api/leads/contacts/{lead_id}")
@app.delete("/api/leads/contacts/{lead_id}/")
async def delete_contact_lead(
    lead_id: int, 
    current_user: dict = Depends(require_permission("contact_inquiries"))
):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM contact_leads WHERE id = %s", (lead_id,))
        connection.commit()
        return {"ok": True, "message": "Contact lead deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

# --- Free Trials ---
@app.put("/leads/trials/{lead_id}")
@app.put("/leads/trials/{lead_id}/")
@app.put("/api/leads/trials/{lead_id}")
@app.put("/api/leads/trials/{lead_id}/")
async def update_trial_lead(
    lead_id: int, 
    payload: UpdateTrialLeadPayload, 
    current_user: dict = Depends(require_permission("free_trials"))
):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM trial_leads WHERE id = %s", (lead_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Trial lead not found")
        
        updates = []
        values = []
        for field, value in payload.dict(exclude_unset=True).items():
            if value is not None:
                updates.append(f"{field} = %s")
                values.append(value)
        
        if updates:
            values.append(lead_id)
            sql = f"UPDATE trial_leads SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(sql, tuple(values))
            connection.commit()
            
        return {"ok": True, "message": "Trial lead updated successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/leads/trials/{lead_id}")
@app.delete("/leads/trials/{lead_id}/")
@app.delete("/api/leads/trials/{lead_id}")
@app.delete("/api/leads/trials/{lead_id}/")
async def delete_trial_lead(
    lead_id: int, 
    current_user: dict = Depends(require_permission("free_trials"))
):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM trial_leads WHERE id = %s", (lead_id,))
        connection.commit()
        return {"ok": True, "message": "Trial lead deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

# --- Onboarding Applications ---
@app.put("/leads/onboarding/{company_id}")
@app.put("/leads/onboarding/{company_id}/")
@app.put("/api/leads/onboarding/{company_id}")
@app.put("/api/leads/onboarding/{company_id}/")
async def update_onboarding_company(
    company_id: int, 
    payload: UpdateOnboardingCompanyPayload, 
    current_user: dict = Depends(require_permission("onboardings"))
):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM onboarding_companies WHERE id = %s", (company_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Onboarding company not found")
        
        updates = []
        values = []
        for field, value in payload.dict(exclude_unset=True).items():
            if value is not None:
                updates.append(f"{field} = %s")
                values.append(value)
        
        if updates:
            values.append(company_id)
            sql = f"UPDATE onboarding_companies SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(sql, tuple(values))
            connection.commit()
            
        return {"ok": True, "message": "Onboarding company updated successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/leads/onboarding/{company_id}")
@app.delete("/leads/onboarding/{company_id}/")
@app.delete("/api/leads/onboarding/{company_id}")
@app.delete("/api/leads/onboarding/{company_id}/")
async def delete_onboarding_company(
    company_id: int, 
    current_user: dict = Depends(require_permission("onboardings"))
):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM onboarding_users WHERE company_id = %s", (company_id,))
        cursor.execute("DELETE FROM onboarding_properties WHERE company_id = %s", (company_id,))
        cursor.execute("DELETE FROM onboarding_companies WHERE id = %s", (company_id,))
        connection.commit()
        return {"ok": True, "message": "Onboarding company and associated records deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

# --- Newsletters (Delete) ---
@app.delete("/leads/newsletters/{subscriber_id}")
@app.delete("/leads/newsletters/{subscriber_id}/")
@app.delete("/api/leads/newsletters/{subscriber_id}")
@app.delete("/api/leads/newsletters/{subscriber_id}/")
async def delete_newsletter_subscriber(
    subscriber_id: int, 
    current_user: dict = Depends(require_permission("newsletter_list"))
):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM newsletter_subscribers WHERE id = %s", (subscriber_id,))
        connection.commit()
        return {"ok": True, "message": "Newsletter subscriber deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/seo")
@app.get("/seo/")
@app.get("/api/seo")
@app.get("/api/seo/")
async def get_seo(page_path: Optional[str] = None):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if page_path:
            cursor.execute("SELECT * FROM seo_settings WHERE page_path = %s", (page_path,))
            result = cursor.fetchone()
            return result if result else {}
        else:
            cursor.execute("SELECT * FROM seo_settings")
            results = cursor.fetchall()
            return {row["page_path"]: row for row in results}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/seo")
@app.post("/seo/")
@app.post("/api/seo")
@app.post("/api/seo/")
async def update_seo(payload: SeoSettingsPayload, current_user: dict = Depends(require_permission("seo"))):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM seo_settings WHERE page_path = %s", (payload.page_path,))
        existing = cursor.fetchone()
        
        priority_str = str(payload.priority) if payload.priority is not None else (str(existing.get("priority", "0.8")) if existing else "0.8")
        in_sitemap_val = 1 if payload.in_sitemap is not False else 0
        changefreq_val = payload.changefreq or (existing.get("changefreq", "monthly") if existing else "monthly")
        title_val = payload.title if payload.title is not None else (existing.get("title", "") if existing else "")
        desc_val = payload.description if payload.description is not None else (existing.get("description", "") if existing else "")
        kw_val = payload.keywords if payload.keywords is not None else (existing.get("keywords", "") if existing else "")
        og_t_val = payload.og_title if payload.og_title is not None else (existing.get("og_title", "") if existing else "")
        og_d_val = payload.og_description if payload.og_description is not None else (existing.get("og_description", "") if existing else "")
        og_i_val = payload.og_image if payload.og_image is not None else (existing.get("og_image", "") if existing else "")

        sql = """
            INSERT INTO seo_settings (page_path, title, description, keywords, og_title, og_description, og_image, in_sitemap, changefreq, priority)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                title = VALUES(title),
                description = VALUES(description),
                keywords = VALUES(keywords),
                og_title = VALUES(og_title),
                og_description = VALUES(og_description),
                og_image = VALUES(og_image),
                in_sitemap = VALUES(in_sitemap),
                changefreq = VALUES(changefreq),
                priority = VALUES(priority)
        """
        values = (
            payload.page_path, title_val, desc_val, kw_val,
            og_t_val, og_d_val, og_i_val,
            in_sitemap_val,
            changefreq_val,
            priority_str
        )
        cursor.execute(sql, values)
        connection.commit()
        return {"ok": True, "message": "SEO settings saved successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/sitemap-entries")
@app.get("/sitemap-entries/")
@app.get("/api/sitemap-entries")
@app.get("/api/sitemap-entries/")
async def get_sitemap_entries():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        # 1. Fetch custom SEO settings for pages
        cursor.execute("SELECT page_path, in_sitemap, changefreq, priority, updated_at FROM seo_settings")
        seo_rows = cursor.fetchall()
        seo_map = {row["page_path"]: row for row in seo_rows}
        
        # 2. Fetch all published blogs
        cursor.execute("SELECT slug, title, in_sitemap, updated_at, created_at FROM blogs WHERE status = 'published'")
        blogs = cursor.fetchall()
        
        return {
            "seo_map": seo_map,
            "blogs": blogs
        }
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/robots-txt")
@app.get("/robots-txt/")
@app.get("/api/robots-txt")
@app.get("/api/robots-txt/")
async def get_robots_txt():
    default_robots = "User-agent: *\nAllow: /\n\nSitemap: https://innrly.com/sitemap.xml\n"
    try:
        p_robots = Path(__file__).parent.parent / "frontend" / "public" / "robots.txt"
        if p_robots.exists():
            default_robots = p_robots.read_text(encoding="utf-8")
    except Exception:
        pass

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT setting_value FROM site_settings WHERE setting_key = 'robots_txt'")
            row = cursor.fetchone()
            content = row["setting_value"] if (row and row.get("setting_value") and row["setting_value"].strip()) else default_robots
            return {"content": content}
        finally:
            cursor.close()
            connection.close()
    except Exception:
        return {"content": default_robots}

@app.post("/robots-txt")
@app.post("/robots-txt/")
@app.post("/api/robots-txt")
@app.post("/api/robots-txt/")
async def save_robots_txt(payload: SiteSettingPayload, current_user: dict = Depends(require_permission("seo"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        val = payload.value if payload.value is not None else (payload.content if payload.content is not None else "")
        cursor.execute("""
            INSERT INTO site_settings (setting_key, setting_value)
            VALUES ('robots_txt', %s)
            ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
        """, (val,))
        connection.commit()
        return {"ok": True, "message": "Robots.txt saved successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/llms-txt")
@app.get("/llms-txt/")
@app.get("/api/llms-txt")
@app.get("/api/llms-txt/")
async def get_llms_txt():
    default_llms = "# Innrly\n\n> Hotel management software for back-office automation, business intelligence, and labor management.\n"
    default_llms_full = "# Innrly Full Documentation\n"
    try:
        p_llms = Path(__file__).parent.parent / "frontend" / "public" / "llms.txt"
        if p_llms.exists():
            default_llms = p_llms.read_text(encoding="utf-8")
        p_llms_full = Path(__file__).parent.parent / "frontend" / "public" / "llms-full.txt"
        if p_llms_full.exists():
            default_llms_full = p_llms_full.read_text(encoding="utf-8")
    except Exception:
        pass

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute("SELECT setting_key, setting_value FROM site_settings WHERE setting_key IN ('llms_txt', 'llms_full_txt')")
            rows = cursor.fetchall()
            data = {r["setting_key"]: r["setting_value"] for r in rows}
            db_llms = data.get("llms_txt")
            db_llms_full = data.get("llms_full_txt")
            return {
                "llms_txt": db_llms if (db_llms and len(db_llms.strip()) > 100) else default_llms,
                "llms_full_txt": db_llms_full if (db_llms_full and len(db_llms_full.strip()) > 100) else default_llms_full
            }
        finally:
            cursor.close()
            connection.close()
    except Exception:
        return {
            "llms_txt": default_llms,
            "llms_full_txt": default_llms_full
        }

@app.post("/llms-txt")
@app.post("/llms-txt/")
@app.post("/api/llms-txt")
@app.post("/api/llms-txt/")
async def save_llms_txt(payload: dict, current_user: dict = Depends(require_permission("seo"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        if "llms_txt" in payload:
            cursor.execute("""
                INSERT INTO site_settings (setting_key, setting_value)
                VALUES ('llms_txt', %s)
                ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
            """, (payload["llms_txt"],))
        if "llms_full_txt" in payload:
            cursor.execute("""
                INSERT INTO site_settings (setting_key, setting_value)
                VALUES ('llms_full_txt', %s)
                ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
            """, (payload["llms_full_txt"],))
        connection.commit()
        return {"ok": True, "message": "LLMs documentation saved successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/settings/scripts")
@app.get("/settings/scripts/")
@app.get("/api/settings/scripts")
@app.get("/api/settings/scripts/")
@app.get("/scripts")
@app.get("/scripts/")
async def get_site_scripts():
    connection = None
    cursor = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT ga4_id, gtm_id, header_tags, footer_tags, is_active FROM site_scripts WHERE key_name = 'global' LIMIT 1")
        result = cursor.fetchone()
        if result:
            return {
                "ga4_id": result.get("ga4_id") or "G-TJZT02L07P",
                "gtm_id": result.get("gtm_id"),
                "header_tags": result.get("header_tags"),
                "footer_tags": result.get("footer_tags"),
                "is_active": bool(result.get("is_active", 1))
            }
        return {
            "ga4_id": "G-TJZT02L07P",
            "gtm_id": None,
            "header_tags": None,
            "footer_tags": None,
            "is_active": True
        }
    except Exception as e:
        return {
            "ga4_id": "G-TJZT02L07P",
            "gtm_id": None,
            "header_tags": None,
            "footer_tags": None,
            "is_active": True
        }
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if connection:
            try:
                connection.close()
            except Exception:
                pass

@app.post("/settings/scripts")
@app.post("/settings/scripts/")
@app.post("/api/settings/scripts")
@app.post("/api/settings/scripts/")
@app.post("/scripts")
@app.post("/scripts/")
async def update_site_scripts(payload: SiteScriptsPayload, current_user: dict = Depends(require_permission("seo"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS site_scripts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                key_name VARCHAR(50) NOT NULL UNIQUE DEFAULT 'global',
                ga4_id VARCHAR(50) DEFAULT 'G-TJZT02L07P',
                gtm_id VARCHAR(50) DEFAULT NULL,
                header_tags MEDIUMTEXT DEFAULT NULL,
                footer_tags MEDIUMTEXT DEFAULT NULL,
                is_active TINYINT(1) DEFAULT 1,
                updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """)
        
        sql = """
            INSERT INTO site_scripts (key_name, ga4_id, gtm_id, header_tags, footer_tags, is_active)
            VALUES ('global', %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                ga4_id = VALUES(ga4_id),
                gtm_id = VALUES(gtm_id),
                header_tags = VALUES(header_tags),
                footer_tags = VALUES(footer_tags),
                is_active = VALUES(is_active)
        """
        values = (
            payload.ga4_id,
            payload.gtm_id,
            payload.header_tags,
            payload.footer_tags,
            1 if payload.is_active else 0
        )
        cursor.execute(sql, values)
        connection.commit()
        return {"ok": True, "message": "Header and footer tags saved successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

class TestSmtpPayload(BaseModel):
    host: Optional[str] = None
    port: Optional[int] = None
    user: Optional[str] = None
    password: Optional[str] = None
    from_email: Optional[str] = None
    to_email: Optional[str] = None

@app.get("/settings")
@app.get("/settings/")
@app.get("/api/settings")
@app.get("/api/settings/")
async def get_settings():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key VARCHAR(191) PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        cursor.execute("SELECT setting_key, setting_value FROM site_settings")
        results = cursor.fetchall()
        settings_dict = {row["setting_key"]: row["setting_value"] for row in results}
        
        # Populate defaults from environment if not yet stored in DB
        defaults = {
            "smtp_host": os.environ.get("SMTP_HOST", "smtp.office365.com"),
            "smtp_port": os.environ.get("SMTP_PORT", "587"),
            "smtp_user": os.environ.get("SMTP_USER", "donotreply@innrly.com"),
            "smtp_password": os.environ.get("SMTP_PASSWORD", "Laplace9!"),
            "email_from": os.environ.get("EMAIL_FROM", "donotreply@innrly.com")
        }
        for k, v in defaults.items():
            if k not in settings_dict and v:
                settings_dict[k] = v
                
        return settings_dict
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/settings")
@app.post("/settings/")
@app.post("/api/settings")
@app.post("/api/settings/")
async def update_setting(payload: SiteSettingPayload, current_user: dict = Depends(require_permission("settings"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS site_settings (
                setting_key VARCHAR(191) PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        sql = """
            INSERT INTO site_settings (setting_key, setting_value)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value)
        """
        cursor.execute(sql, (payload.key, payload.value))
        connection.commit()
        return {"ok": True, "message": "Setting updated successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/settings/test-smtp")
@app.post("/settings/test-smtp/")
@app.post("/api/settings/test-smtp")
@app.post("/api/settings/test-smtp/")
async def test_smtp_connection(payload: TestSmtpPayload, current_user: dict = Depends(require_permission("settings"))):
    smtp_cfg = get_smtp_config()
    host = payload.host or smtp_cfg["host"]
    port = payload.port or smtp_cfg["port"]
    user = payload.user if payload.user is not None else smtp_cfg["user"]
    password = payload.password if payload.password is not None else smtp_cfg["password"]
    from_email = payload.from_email or smtp_cfg["from_email"]
    to_email = payload.to_email or user or from_email or "donotreply@innrly.com"
    
    try:
        test_body = (
            _heading_html("Innrly SMTP Test Succeeded")
            + _para_html(
                f"Outgoing mail server at <strong>{_esc(host)}:{_esc(port)}</strong> is operational.",
                margin_bottom=0,
            )
        )
        test_html = get_email_template(
            "Innrly Control Hub: SMTP Connection Test",
            test_body,
            preheader="SMTP connection test succeeded.",
            category="System Diagnostics",
        )
        msg = _build_email_message(
            from_email,
            to_email,
            "Innrly Control Hub: SMTP Connection Test",
            test_html,
        )
        
        with smtplib.SMTP(host, port, timeout=15) as server:
            if user and password:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(user, password)
            server.sendmail(from_email, [to_email], msg.as_string())
            
        return {"ok": True, "message": f"SMTP test successful! Test email delivered to {to_email} via {host}:{port}"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"SMTP test failed: {e}")

@app.get("/blog-categories")
@app.get("/blog-categories/")
@app.get("/api/blog-categories")
@app.get("/api/blog-categories/")
async def get_blog_categories():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM blog_categories ORDER BY name ASC")
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/blog")
@app.get("/blog/")
@app.get("/api/blog")
@app.get("/api/blog/")
async def get_blogs(category: Optional[str] = None):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if category and category != "All":
            cursor.execute("""
                SELECT b.*, c.name as category_name, c.slug as category_slug 
                FROM blogs b 
                LEFT JOIN blog_categories c ON b.category_id = c.id 
                WHERE c.slug = %s OR c.name = %s
                ORDER BY b.created_at DESC
            """, (category, category))
        else:
            cursor.execute("""
                SELECT b.*, c.name as category_name, c.slug as category_slug 
                FROM blogs b 
                LEFT JOIN blog_categories c ON b.category_id = c.id 
                ORDER BY b.created_at DESC
            """)
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/blog/{slug}")
@app.get("/blog/{slug}/")
@app.get("/api/blog/{slug}")
@app.get("/api/blog/{slug}/")
async def get_blog_by_slug(slug: str):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT b.*, c.name as category_name, c.slug as category_slug 
            FROM blogs b 
            LEFT JOIN blog_categories c ON b.category_id = c.id 
            WHERE b.slug = %s
        """, (slug,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Blog post not found")
        return result
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/blog")
@app.post("/blog/")
@app.post("/api/blog")
@app.post("/api/blog/")
async def create_or_update_blog(payload: BlogPostPayload, current_user: dict = Depends(require_permission("blogs"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        if payload.id:
            # Update existing
            sql = """
                UPDATE blogs 
                SET title = %s, meta_title = %s, slug = %s, content = %s, summary = %s, 
                    meta_description = %s, author = %s, category_id = %s, 
                    featured_image = %s, featured_image_alt = %s, status = %s, in_sitemap = %s
                WHERE id = %s
            """
            values = (
                payload.title, payload.meta_title, payload.slug, payload.content, payload.summary,
                payload.meta_description, payload.author, payload.category_id,
                payload.featured_image, payload.featured_image_alt, payload.status,
                1 if payload.in_sitemap else 0,
                payload.id
            )
            cursor.execute(sql, values)
            connection.commit()
            return {"ok": True, "message": "Blog post updated successfully", "id": payload.id}
        else:
            # Create new
            sql = """
                INSERT INTO blogs (title, meta_title, slug, content, summary, meta_description, author, category_id, featured_image, featured_image_alt, status, in_sitemap)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                payload.title, payload.meta_title, payload.slug, payload.content, payload.summary,
                payload.meta_description, payload.author, payload.category_id,
                payload.featured_image, payload.featured_image_alt, payload.status,
                1 if payload.in_sitemap else 0
            )
            cursor.execute(sql, values)
            connection.commit()
            new_id = cursor.lastrowid
            return {"ok": True, "message": "Blog post created successfully", "id": new_id}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/blog/{id}")
@app.delete("/blog/{id}/")
@app.delete("/api/blog/{id}")
@app.delete("/api/blog/{id}/")
async def delete_blog(id: int, current_user: dict = Depends(require_permission("blogs"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM blogs WHERE id = %s", (id,))
        connection.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Blog post not found")
        return {"ok": True, "message": "Blog post deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

class BlogQuickUpdatePayload(BaseModel):
    status: Optional[str] = None
    in_sitemap: Optional[bool] = None

@app.post("/blog/{id}/quick-update")
@app.post("/blog/{id}/quick-update/")
@app.post("/api/blog/{id}/quick-update")
@app.post("/api/blog/{id}/quick-update/")
@app.patch("/blog/{id}/quick-update")
@app.patch("/blog/{id}/quick-update/")
@app.patch("/api/blog/{id}/quick-update")
@app.patch("/api/blog/{id}/quick-update/")
async def quick_update_blog(id: int, payload: BlogQuickUpdatePayload, current_user: dict = Depends(require_permission("blogs"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        updates = []
        values = []
        if payload.status is not None:
            updates.append("status = %s")
            values.append(payload.status)
        if payload.in_sitemap is not None:
            updates.append("in_sitemap = %s")
            values.append(1 if payload.in_sitemap else 0)
        
        if updates:
            values.append(id)
            sql = f"UPDATE blogs SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(sql, tuple(values))
            connection.commit()
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Blog post not found")
        return {"ok": True, "message": "Blog updated successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/admin/blogs/upload-featured-image")
@app.post("/admin/blogs/upload-featured-image/")
@app.post("/api/admin/blogs/upload-featured-image")
@app.post("/api/admin/blogs/upload-featured-image/")
async def upload_blog_featured_image(file: UploadFile = File(...), current_user: dict = Depends(require_permission("blogs"))):
    try:
        raw_filename = os.path.basename(file.filename or "blog_image.png")
        ext = os.path.splitext(raw_filename)[1].lower()
        allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
        if ext not in allowed_exts:
            raise HTTPException(status_code=400, detail="Invalid image file extension")
        
        clean_name = "".join(c for c in raw_filename if c.isalnum() or c in "._-")
        filename = f"blog_{int(time.time())}_{clean_name}"
        filepath = os.path.join("uploads", filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return {"ok": True, "url": f"/uploads/{filename}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload error: {e}")

@app.post("/upload")
@app.post("/upload/")
async def upload_image(file: UploadFile = File(...), current_user: dict = Depends(get_current_user)):
    raw_filename = os.path.basename(file.filename or "image.png")
    ext = os.path.splitext(raw_filename)[1].lower()
    allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail="Invalid image file extension")
    
    # Generate unique safe filename
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    clean_name = "".join(c for c in raw_filename if c.isalnum() or c in "._-")
    safe_filename = f"{timestamp}_{clean_name}"
    file_path = os.path.join("uploads", safe_filename)
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not save file: {str(e)}")
        
    return {"url": f"/uploads/{safe_filename}"}

@app.get("/integrations")
@app.get("/integrations/")
async def get_all_integrations():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM integrations ORDER BY name ASC")
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/integrations")
@app.post("/integrations/")
async def create_or_update_integration(payload: IntegrationPayload, current_user: dict = Depends(require_permission("settings"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        if payload.id:
            # Update existing
            sql = """
                UPDATE integrations 
                SET name = %s, initials = %s, category = %s, hue = %s, domain = %s, 
                    image_url = %s, badge = %s, to_url = %s
                WHERE id = %s
            """
            values = (
                payload.name, payload.initials, payload.category, payload.hue, payload.domain,
                payload.image_url, payload.badge, payload.to_url, payload.id
            )
            cursor.execute(sql, values)
            connection.commit()
            return {"ok": True, "message": "Integration updated successfully", "id": payload.id}
        else:
            # Create new
            sql = """
                INSERT INTO integrations (name, initials, category, hue, domain, image_url, badge, to_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                payload.name, payload.initials, payload.category, payload.hue, payload.domain,
                payload.image_url, payload.badge, payload.to_url
            )
            cursor.execute(sql, values)
            connection.commit()
            new_id = cursor.lastrowid
            return {"ok": True, "message": "Integration created successfully", "id": new_id}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/integrations/{id}")
@app.delete("/integrations/{id}/")
async def delete_integration(id: int, current_user: dict = Depends(require_permission("settings"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM integrations WHERE id = %s", (id,))
        connection.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Integration not found")
        return {"ok": True, "message": "Integration deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/pms")
@app.get("/pms/")
async def get_pms_integrations():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM integrations WHERE category = 'pms' ORDER BY name ASC")
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/pms")
@app.post("/pms/")
async def create_or_update_pms(payload: PmsIntegrationPayload, current_user: dict = Depends(require_permission("settings"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        if payload.id:
            # Update existing
            sql = """
                UPDATE integrations 
                SET name = %s, initials = %s, category = 'pms', hue = %s, domain = %s, 
                    image_url = %s, badge = %s, to_url = %s
                WHERE id = %s
            """
            values = (
                payload.name, payload.initials, payload.hue, payload.domain,
                payload.image_url, payload.badge, payload.to_url, payload.id
            )
            cursor.execute(sql, values)
            connection.commit()
            return {"ok": True, "message": "PMS integration updated successfully", "id": payload.id}
        else:
            # Create new
            sql = """
                INSERT INTO integrations (name, initials, category, hue, domain, image_url, badge, to_url)
                VALUES (%s, %s, 'pms', %s, %s, %s, %s, %s)
            """
            values = (
                payload.name, payload.initials, payload.hue, payload.domain,
                payload.image_url, payload.badge, payload.to_url
            )
            cursor.execute(sql, values)
            connection.commit()
            new_id = cursor.lastrowid
            return {"ok": True, "message": "PMS integration created successfully", "id": new_id}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.delete("/pms/{id}")
@app.delete("/pms/{id}/")
async def delete_pms(id: int, current_user: dict = Depends(require_permission("settings"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM integrations WHERE id = %s AND category = 'pms'", (id,))
        connection.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="PMS integration not found")
        return {"ok": True, "message": "PMS integration deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

# ==================== TELEMETRY & HEALTH CHECK APIS ====================

@app.get("/health")
@app.get("/health/")
@app.get("/api/health")
@app.get("/api/health/")
@app.get("/api/public/health")
@app.get("/api/public/health/")
async def health_check():
    return {
        "status": "ok",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "innrly-backend"
    }

class TelemetryEvent(BaseModel):
    event: str
    properties: Optional[dict] = None
    timestamp: Optional[str] = None
    path: Optional[str] = None
    referrer: Optional[str] = None
    ts: Optional[str] = None

@app.post("/telemetry")
@app.post("/telemetry/")
@app.post("/api/telemetry")
@app.post("/api/telemetry/")
@app.post("/events")
@app.post("/events/")
@app.post("/api/events")
@app.post("/api/events/")
async def save_telemetry(payload: TelemetryEvent, request: Request):
    client_ip = request.client.host if request.client else "127.0.0.1"
    event_time = payload.timestamp or payload.ts or datetime.utcnow().isoformat()
    event_path = payload.path or (payload.properties.get("path") if payload.properties else "")
    print(f"[Telemetry] Event '{payload.event}' (path: {event_path}) from IP {client_ip} at {event_time}.")
    return {"ok": True, "message": "Telemetry received"}

# ==================== TESTIMONIALS API ====================

class TestimonialPayload(BaseModel):
    id: Optional[int] = None
    page: Optional[str] = "homepage"
    quote: str
    name: str
    title: str
    company: Optional[str] = ""
    avatar: Optional[str] = ""
    rating: Optional[int] = 5
    is_homepage: Optional[bool] = True
    display_order: Optional[int] = 0
    status: Optional[str] = "active"

@app.get("/testimonials")
@app.get("/testimonials/")
async def get_public_testimonials(page: Optional[str] = None):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        if page and page != "all":
            cursor.execute(
                "SELECT * FROM testimonials WHERE status = 'active' AND (page = %s OR (page = 'homepage' AND %s = 'homepage')) ORDER BY display_order ASC, id DESC",
                (page, page)
            )
        else:
            cursor.execute("SELECT * FROM testimonials WHERE status = 'active' ORDER BY display_order ASC, id DESC")
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.get("/admin/testimonials")
@app.get("/admin/testimonials/")
async def get_admin_testimonials(current_user: dict = Depends(require_permission("testimonials"))):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM testimonials ORDER BY display_order ASC, id DESC")
        return cursor.fetchall()
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/admin/testimonials")
@app.post("/admin/testimonials/")
@app.post("/testimonials")
@app.post("/testimonials/")
async def create_or_update_testimonial(payload: TestimonialPayload, current_user: dict = Depends(require_permission("testimonials"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        is_hp = 1 if (payload.is_homepage or payload.page == "homepage") else 0
        if payload.id:
            sql = """
                UPDATE testimonials 
                SET page = %s, quote = %s, name = %s, title = %s, company = %s, 
                    avatar = %s, rating = %s, is_homepage = %s, display_order = %s, status = %s
                WHERE id = %s
            """
            values = (
                payload.page or "homepage", payload.quote, payload.name, payload.title,
                payload.company or "", payload.avatar or "", payload.rating or 5,
                is_hp, payload.display_order or 0, payload.status or "active", payload.id
            )
            cursor.execute(sql, values)
            connection.commit()
            return {"ok": True, "message": "Testimonial updated successfully", "id": payload.id}
        else:
            sql = """
                INSERT INTO testimonials (page, quote, name, title, company, avatar, rating, is_homepage, display_order, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            values = (
                payload.page or "homepage", payload.quote, payload.name, payload.title,
                payload.company or "", payload.avatar or "", payload.rating or 5,
                is_hp, payload.display_order or 0, payload.status or "active"
            )
            cursor.execute(sql, values)
            connection.commit()
            new_id = cursor.lastrowid
            return {"ok": True, "message": "Testimonial created successfully", "id": new_id}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.put("/admin/testimonials/{id}")
@app.put("/admin/testimonials/{id}/")
async def update_testimonial(id: int, payload: TestimonialPayload, current_user: dict = Depends(require_permission("testimonials"))):
    payload.id = id
    return await create_or_update_testimonial(payload, current_user)

@app.delete("/admin/testimonials/{id}")
@app.delete("/admin/testimonials/{id}/")
@app.delete("/testimonials/{id}")
@app.delete("/testimonials/{id}/")
async def delete_testimonial(id: int, current_user: dict = Depends(require_permission("testimonials"))):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("DELETE FROM testimonials WHERE id = %s", (id,))
        connection.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Testimonial not found")
        return {"ok": True, "message": "Testimonial deleted successfully"}
    except Error as e:
        raise HTTPException(status_code=500, detail=f"Database error: {e}")
    finally:
        cursor.close()
        connection.close()

@app.post("/admin/testimonials/upload-avatar")
@app.post("/admin/testimonials/upload-avatar/")
async def upload_testimonial_avatar(file: UploadFile = File(...), current_user: dict = Depends(require_permission("testimonials"))):
    try:
        raw_filename = os.path.basename(file.filename or "avatar.png")
        ext = os.path.splitext(raw_filename)[1].lower()
        allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
        if ext not in allowed_exts:
            raise HTTPException(status_code=400, detail="Invalid image file extension")
        
        clean_name = "".join(c for c in raw_filename if c.isalnum() or c in "._-")
        filename = f"avatar_{int(time.time())}_{clean_name}"
        filepath = os.path.join("uploads", filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return {"ok": True, "url": f"/uploads/{filename}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload error: {e}")

@app.post("/admin/seo/upload-og-image")
@app.post("/admin/seo/upload-og-image/")
@app.post("/admin/seo/upload-image")
@app.post("/admin/seo/upload-image/")
@app.post("/upload")
@app.post("/upload/")
@app.post("/api/upload")
@app.post("/api/upload/")
async def upload_seo_og_image(file: UploadFile = File(...), current_user: dict = Depends(require_permission("seo"))):
    try:
        raw_filename = os.path.basename(file.filename or "og_image.png")
        ext = os.path.splitext(raw_filename)[1].lower()
        allowed_exts = {".jpg", ".jpeg", ".png", ".webp", ".svg", ".gif"}
        if ext not in allowed_exts:
            raise HTTPException(status_code=400, detail="Invalid image file extension. Supported: JPG, PNG, WebP, SVG, GIF.")
        
        clean_name = "".join(c for c in raw_filename if c.isalnum() or c in "._-")
        filename = f"og_{int(time.time())}_{clean_name}"
        filepath = os.path.join("uploads", filename)
        with open(filepath, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        return {"ok": True, "url": f"/uploads/{filename}"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload error: {e}")

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8005))
    uvicorn.run("app:app", host="127.0.0.1", port=port, reload=False)