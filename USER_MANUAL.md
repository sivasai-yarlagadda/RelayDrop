# RelayDrop v2 — Illustrated User Manual

Welcome to **RelayDrop v2**. This manual explains the **two ways to run RelayDrop** (Native Python vs. Docker Single/Dual), their advantages, step-by-step setup, and every Home, Office, Reviewer, and Admin workflow.

![RelayDrop Local Network & Storage Overview](docs/images/01-lan-architecture.svg)

---

## 1. Two Ways to Run RelayDrop v2 (Native Python vs. Docker)

| Feature | Native Python (`start.bat`) — *Best for Windows Laptops* | Docker (`start_docker.bat`) — *Best for Dual Mode & Servers* |
| :--- | :--- | :--- |
| **Active Ports** | **One port at a time** (switching ports moves the server to the new port) | **`[1]` Single port** OR **`[2]` Two ports simultaneously** (Home + Office side-by-side) |
| **Requirement** | Python 3.8+ only (zero `pip` installs) | Docker Desktop (Windows/Mac) or Docker Engine (Linux/NAS) |
| **Speed & Memory** | **~50 MB RAM**, starts in <1 second | **~1–2 GB RAM** on Windows (runs inside WSL 2 VM) |
| **Port Editing** | **Editable live inside the browser UI** | Chosen at launch in `start_docker.bat` (locked inside UI) |
| **`.local` Domain (mDNS)** | Works natively across Wi-Fi & Ethernet | Works on Linux (`--network host`); on Windows use Wi-Fi/LAN IP links |
| **Key Advantage** | Fastest, lightest daily workflow on Windows | Isolated `home_data/` & `office_data/` containers, side-by-side tabs, and auto-restart on 24/7 servers/NAS |

> **Need help picking a safe port?** See **[PORTS_GUIDE.md](PORTS_GUIDE.md)** for recommended ports, browser-blocked ports (like `6666`), and how to check free ports on Windows.

---

## 2. Launching RelayDrop v2

### Edition A: Native Python (`start.bat`) — Single Port, Fastest on Windows

1. Extract `RelayDrop_v2` to a permanent folder (e.g., `C:\Users\YourName\RelayDrop_v2\`).
2. Confirm your Windows Wi-Fi/Ethernet network profile is set to **Private** (*Windows Settings -> Network & Internet*).
3. *(First time only)* Right-click **`allow_firewall.bat`** -> **Run as administrator** and enter your port (default `8000`).
4. Double-click **`start.bat`**. There are **zero terminal prompts**—your browser opens directly to the **Launch RelayDrop Workspace** modal:

![Launch RelayDrop Workspace Setup Screen](docs/images/06-launch-setup-wizard.svg)

5. Pick **Home Mode** (Emerald-Teal) or **Office Mode** (Royal Indigo), enter your **Local Domain Name** (`relaydrop.local`) and **Port Number** (any safe port from `PORTS_GUIDE.md`), and click **Launch Workspace**.
   - *Note*: In Native mode, only **one** port is active at a time. When you change ports in the UI, RelayDrop closes the old port and rebinds cleanly in-process to the new port.

---

### Edition B: Docker (`start_docker.bat`) — Single OR Dual Simultaneous Mode

1. Open **Docker Desktop** and wait until the bottom-left indicator turns green (**Engine running**).
2. *(First time only)* Right-click **`allow_firewall.bat`** -> **Run as administrator** and allow the port(s) you plan to use (e.g., `8000` and `8080`).
3. Double-click **`start_docker.bat`**. You will see a 2-option menu:
   - **`[1] Single Container`**: Enter one port (default `8000`). Opens the interactive browser Setup Wizard so you can run either Home or Office.
   - **`[2] Both Simultaneously`**: Enter a **Home port** (default `8000`) and an **Office port** (default `8080`). Starts **two isolated containers** and opens **both browser tabs automatically**:

![Docker Dual Launcher CMD Example](docs/images/05-docker-launcher-cmd.svg)

4. When running in **Dual Simultaneous Mode**, each tab displays a **1-click companion button** (`Open Office (:8080) ↗` on the Home tab, and `Open Home (:8000) ↗` on the Office tab) so you can jump between both isolated workspaces instantly:

![Docker Dual Simultaneous Tabs](docs/images/07-dual-docker-tabs.svg)

- **Stop single container**: `docker compose down`
- **Stop both simultaneous containers**: `docker compose --profile home --profile office down`
- *(Your uploaded files remain safely stored on disk in `uploads/`, `home_data\uploads\`, or `office_data\uploads\`.)*

---

## 3. Workspace Walkthroughs

### A. Home Mode — Quick Share

Designed for fast, clutter-free transfers between your own laptops and phones. Only **Quick Share**, **Track & Download**, and **Admin** tabs are displayed.

![Quick Share UI Example](docs/images/02-quick-share-ui.svg)

1. Drag and drop one or more files into the upload zone.
2. Optionally set a sender name, expiry window (`1h`, `24h`, `7d`), allowed network, or **One-time download** (auto-deletes immediately after first download).
3. Click **Upload & Generate Code** to generate a short code (`QCK-XXXX`), direct link, and scannable offline QR code.

---

### B. Office Mode — Handoff, Instant Share & Approvals

Designed for teams: includes **Office Handoff**, **Instant Share**, **Track & Download**, **Reviewer Queue**, and **Admin**.

1. **Office Handoff**: Enter **Full Name**, **Employee ID**, **Department**, **Urgency**, and summary note, attach document(s), and click **Submit for Approval** to receive a Tracking ID (`DOC-XXXX`).
2. **Instant Share**: Fast file drop for ad-hoc team transfers (slides, archives) without approval metadata.
3. **Track & Download + v2 Revisions**:

![Track & Download and Revision v2 Example](docs/images/03-office-approval-flow.svg)

   - Enter a Tracking ID to view the **3-step progress bar** (`Submitted` -> `Reviewer Queue / In Review` -> `Approved` or `Needs Revision`), preview PDFs/images inline, or download files.
   - If marked **Needs Revision**, upload updated files in the amber **Upload Revised Version (v2)** box under the same Tracking ID.

4. **Reviewer Queue (PIN Protected)**:
   - Unlock with the Reviewer PIN (default `1234` in `config.json`) and an optional Reviewer Name (defaults to `Reviewer`).
   - Filter by status, urgency, or keyword; preview/download files; click **In Review**, **Approve**, or **Needs Revision** with a comment; or export `activity_log.csv`.

---

### C. Admin Console & Admin-Only Mode Switching

![Admin Console Example](docs/images/04-admin-console-ui.svg)

1. Open the **Admin** tab and sign in with `adminconfig.json` credentials (default: **`admin`** / **`admin123`**).
2. View **All Active Tracks**, monitor **Disk Used**, open or delete any track, and export `activity_log.csv`.
3. **Admin-Only Mode & Setup Switch**: After initial launch, the **Mode & Setup** button in the top header only appears when signed in as **Admin** (and disappears on Sign Out), preventing regular LAN users from altering your workspace mode or port.
4. **Update Admin Password**: Save a new username/password in the **Admin Credentials** card (stored as a salted PBKDF2-SHA256 hash in `adminconfig.json`).

---

## 4. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| Browser shows `ERR_UNSAFE_PORT` | You picked a browser-blocked port (such as `6666`). Change `"port"` in `config.json` to a safe port like `8000`, `8080`, or `7070` (see `PORTS_GUIDE.md`). |
| Other PCs/phones cannot connect | Right-click `allow_firewall.bat` -> **Run as administrator** for your port, and verify Windows network profile is set to **Private**. |
| `.local` domain shows `DNS_PROBE_POSSIBLE` | Use the direct **Wi-Fi** or **LAN** IP link shown in the top bar (Windows Docker Desktop blocks `.local` multicast; on native Windows run `ipconfig /flushdns`). |
| Docker says `pipe/docker_engine` not found | Open **Docker Desktop**, wait until it says **Engine running**, then run `start_docker.bat` again. |
| Windows blocks a `.bat` downloaded from GitHub | Right-click the downloaded `.zip` -> **Properties** -> check **Unblock** -> **OK** before extracting. |
| Forgot Admin password | Open `adminconfig.json` in Notepad, remove `"admin_password_hash"`, set `"admin_password": "newpass"`, and save. |
