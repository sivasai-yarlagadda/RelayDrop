# RelayDrop v2 — Illustrated User Manual

Welcome to **RelayDrop v2**. This manual covers native Windows setup, optional Docker deployment, Home vs. Office workspaces, Reviewer approvals, and Admin management.

![RelayDrop Local Network & Storage Overview](docs/images/01-lan-architecture.svg)

---

## 1. System Requirements

- **Native Mode (Recommended for Windows Laptops)**: Windows 10/11 with **Python 3.8+** (zero `pip` packages, zero database setup, ~50 MB RAM).
- **Docker Mode (Optional for Servers / Isolated Instances)**: Docker Desktop (Windows/Mac) or Docker Engine (Linux/NAS).
- **Client Devices**: Any laptop, desktop, Android phone, or iPhone on the **same Wi-Fi or wired LAN** with a web browser. Nothing to install on client devices.

---

## 2. Launching RelayDrop v2

### Option A: Native Windows (`start.bat`) — Full Flexibility
1. Unzip `RelayDrop_v2` into a permanent folder (e.g., `C:\Users\YourName\RelayDrop_v2\`).
2. Confirm your Windows Wi-Fi/Ethernet network profile is set to **Private** (Windows Settings -> Network & Internet).
3. *(First time only)* Right-click **`allow_firewall.bat`** -> **Run as administrator** and enter your port (default `8000`).
4. Double-click **`start.bat`**. Your browser opens straight to the **Launch RelayDrop Workspace** screen:
   - Pick **Home Mode** (Emerald-Teal theme) or **Office Mode** (Royal Indigo theme) with live preview.
   - Enter your **Local Domain Name** (e.g., `relaydrop.local`) and **Port Number** (`1`–`65535`).
   - Click **Launch Workspace**. Both settings are saved to `config.json`, and RelayDrop automatically switches ports and redirects if you changed the port.

### Option B: Docker (`start_docker.bat` or `docker compose`)
1. Open **Docker Desktop** and wait until it says **Engine running**.
2. Double-click **`start_docker.bat`**, enter your desired Docker port (default `8000`), and your browser opens automatically to the Launch Setup screen.
   - *Note*: In Docker, the port is fixed at container launch (change it by re-running `start_docker.bat`), and `.local` mDNS is hidden because Docker Desktop on Windows isolates multicast inside WSL 2—use the displayed **Wi-Fi** or **LAN** IP links instead.
3. **Run Home & Office Side-by-Side**: To run both standalone editions simultaneously on separate ports and upload folders, run:
   ```cmd
   docker compose --profile home --profile office up -d
   ```
   - **Home**: `http://localhost:8000` (`home_data\uploads\`)
   - **Office**: `http://localhost:8080` (`office_data\uploads\`)

---

## 3. Workspace Walkthroughs

### A. Home Mode — Quick Share

Designed for fast, clutter-free file transfers between your own laptops and phones. Only **Quick Share**, **Track & Download**, and **Admin** tabs are shown.

![Quick Share UI Example](docs/images/02-quick-share-ui.svg)

1. Drag and drop one or more files into the upload zone.
2. Optionally set a sender name, expiry window (`1h`, `24h`, `7d`), allowed network, or **One-time download** (deletes immediately after first download).
3. Click **Upload & Generate Code** to get a short code (`QCK-XXXX`), direct link, and scannable offline QR code.

---

### B. Office Mode — Handoff, Instant Share & Approvals

Designed for teams: includes **Office Handoff**, **Instant Share**, **Track & Download**, **Reviewer Queue**, and **Admin**.

1. **Office Handoff**: Enter **Full Name**, **Employee ID**, **Department**, **Urgency**, and summary note, attach document(s), and click **Submit for Approval** to receive a Tracking ID (`DOC-XXXX`).
2. **Instant Share**: Quick file drop for ad-hoc team transfers (slides, archives) without filling out approval metadata.
3. **Track & Download + v2 Revisions**:

![Track & Download and Revision v2 Example](docs/images/03-office-approval-flow.svg)

   - Enter a Tracking ID to view the **3-step progress bar** (`Submitted` -> `Reviewer Queue / In Review` -> `Approved` or `Needs Revision`), preview PDFs/images inline, or download files.
   - If marked **Needs Revision**, use the amber **Upload Revised Version (v2)** box to submit updated files under the same Tracking ID.

4. **Reviewer Queue (PIN Protected)**:
   - Unlock with the Reviewer PIN (default `1234` in `config.json`) and an optional Reviewer Name (defaults to `Reviewer`).
   - Filter by status, urgency, or search query; preview/download latest files; click **In Review**, **Approve**, or **Needs Revision** with a comment; or export `activity_log.csv`.

---

### C. Admin Console & Admin-Only Mode Switching

![Admin Console Example](docs/images/04-admin-console-ui.svg)

1. Open the **Admin** tab and sign in with `adminconfig.json` credentials (default: **`admin`** / **`admin123`**).
2. View **All Active Tracks**, monitor **Disk Used**, open or delete any track, and export `activity_log.csv`.
3. **Switch Mode & Setup**: Once signed in as Admin, the **Mode & Setup** button appears in the top header bar—letting only Admins switch between Home/Office mode, change `.local` domain, or (in native mode) change port live. Signing out hides the button immediately.
4. **Update Admin Password**: Use the **Admin Credentials** card to save a new username/password (stored as a salted PBKDF2-SHA256 hash in `adminconfig.json`).

---

## 4. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| Other PCs/phones cannot connect | Right-click `allow_firewall.bat` -> **Run as administrator** for your port, and set Windows network profile to **Private**. |
| `.local` domain shows `DNS_PROBE_POSSIBLE` | Use the direct Wi-Fi or LAN IP pill shown in the header bar (on Windows, Brave's Secure DNS or Docker WSL 2 can bypass `.local` mDNS). Run `ipconfig /flushdns` after switching domains. |
| Docker says `pipe/docker_engine` not found | Open **Docker Desktop** and wait until the bottom-left indicator says **Engine running**, then retry. |
| Forgot Admin password | Open `adminconfig.json` in Notepad, remove `"admin_password_hash"`, set `"admin_password": "newpass"`, and save. |
