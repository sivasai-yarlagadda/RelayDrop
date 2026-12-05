# RelayDrop v2 — Illustrated User Manual

Welcome to **RelayDrop v2**. This manual explains the **two ways to run RelayDrop** (Native Python vs. Docker), their advantages, step-by-step setup, and every Home, Office, Reviewer, and Admin workflow.

![RelayDrop Local Network & Storage Overview](docs/images/01-lan-architecture.svg)

---

## 1. Two Ways to Run RelayDrop v2 (Choose What Fits You Best)

RelayDrop v2 includes **both** a lightweight **Native Python** edition and an optional **Docker** edition in the same package:

| Feature | Native Python (`start.bat`) — *Recommended for Windows* | Docker (`start_docker.bat` / `docker-compose.yml`) |
| :--- | :--- | :--- |
| **Requirement** | Python 3.8+ only (zero `pip` installs) | Docker Desktop (Windows/Mac) or Docker Engine (Linux/NAS) |
| **Speed & Memory** | **~50 MB RAM**, starts in under 1 second | **~1–2 GB RAM** on Windows (runs inside WSL 2 VM) |
| **Port Switching** | **Fully editable live in the browser UI** | Chosen at launch in `start_docker.bat` (or `docker-compose.yml`) |
| **`.local` Domain (mDNS)** | Works natively across Wi-Fi & Ethernet | Best on Linux (`--network host`); on Windows use Wi-Fi/LAN IP links |
| **Best Advantage** | Fastest and lightest for everyday Windows laptops | **Isolated standalone containers** (run Home on `:8000` and Office on `:8080` simultaneously), auto-restart on 24/7 servers/NAS, and consistent deployment across any OS |

---

## 2. Launching RelayDrop v2

### Edition A: Native Python on Windows (`start.bat`) — Fastest & Most Flexible

1. Extract `RelayDrop_v2` to a permanent folder (e.g., `C:\Users\YourName\RelayDrop_v2\`).
2. Confirm your Windows Wi-Fi/Ethernet network profile is set to **Private** (*Windows Settings -> Network & Internet*).
3. *(First time only)* Right-click **`allow_firewall.bat`** -> **Run as administrator** and enter your port (default `8000`).
4. Double-click **`start.bat`**. There are **zero terminal prompts**—your browser opens straight to the **Launch RelayDrop Workspace** screen:

![Launch RelayDrop Workspace Setup Screen](docs/images/06-launch-setup-wizard.svg)

5. Select **Home Mode** (Emerald-Teal theme) or **Office Mode** (Royal Indigo theme), enter your **Local Domain Name** (`relaydrop.local`) and **Port Number** (`1`–`65535`), and click **Launch Workspace**. If you change the port, RelayDrop automatically restarts on the new port and redirects your browser.

---

### Edition B: Docker (`start_docker.bat` or `docker compose`) — Isolated & Server-Ready

#### Single Container with Interactive Setup (`start_docker.bat`)
1. Open **Docker Desktop** and wait until the bottom-left indicator turns green (**Engine running**).
2. *(First time only)* Right-click **`allow_firewall.bat`** -> **Run as administrator** and allow the port you plan to use (e.g., `8000` or `1234`).
3. Double-click **`start_docker.bat`**, type your desired port number (or press **Enter** for `8000`), and wait for the container to start:

![Docker Launcher CMD Example](docs/images/05-docker-launcher-cmd.svg)

4. Your browser opens automatically to `http://localhost:<your-port>` showing the **Launch RelayDrop Workspace** modal. Pick **Home** or **Office** and click **Launch Workspace**.
   - *Note*: In Docker, the port number is locked to the port you entered in `start_docker.bat`, and the top bar shows your real Windows **Wi-Fi** and **Ethernet LAN** IP links.

#### Running Standalone Home & Office Containers Side-by-Side
To run **both** standalone editions simultaneously in two separate browser tabs with isolated upload folders:

```cmd
docker compose --profile home --profile office up -d
```

- **Home Mode (Tab 1)**: `http://localhost:8000` -> saves files to `home_data\uploads\`
- **Office Mode (Tab 2)**: `http://localhost:8080` -> saves files to `office_data\uploads\`
- **Stop containers anytime**: `docker compose down` (your files remain safely saved on disk).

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
3. **Admin-Only Mode & Setup Switch**: After initial launch, the **Mode & Setup** button in the top header only appears when signed in as **Admin** (and disappears on Sign Out), preventing regular users on the LAN from changing your workspace mode or port.
4. **Update Admin Password**: Save a new username/password in the **Admin Credentials** card (stored as a salted PBKDF2-SHA256 hash in `adminconfig.json`).

---

## 4. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| Other PCs/phones cannot connect | Right-click `allow_firewall.bat` -> **Run as administrator** for your port, and verify Windows network profile is set to **Private**. |
| `.local` domain shows `DNS_PROBE_POSSIBLE` | Use the direct **Wi-Fi** or **LAN** IP link shown in the top bar. On native Windows, run `ipconfig /flushdns` and clear browser DNS cache (`brave://net-internals/#dns`). |
| Docker says `pipe/docker_engine` not found | Open **Docker Desktop**, wait until it says **Engine running**, then run `start_docker.bat` again. |
| Windows blocks a `.bat` downloaded from GitHub | Right-click the downloaded `.zip` -> **Properties** -> check **Unblock** -> **OK** before extracting. |
| Forgot Admin password | Open `adminconfig.json` in Notepad, remove `"admin_password_hash"`, set `"admin_password": "newpass"`, and save. |
