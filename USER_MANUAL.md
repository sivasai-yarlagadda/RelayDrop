# RelayDrop — Illustrated User Manual

Welcome to **RelayDrop**. This manual walks you through setting up, running, and using every workflow in RelayDrop on your home Wi-Fi or office LAN—with visual examples for each screen.

![RelayDrop Local Network & Storage Overview](docs/images/01-lan-architecture.svg)

---

## 1. System Requirements

- **Host PC**: Windows 10 or 11 with **Python 3.8+** installed (zero `pip` packages, zero SQLite/database software, zero internet required).
- **Client Devices**: Any laptop, desktop, Android phone, or iPhone on the **same Wi-Fi or wired LAN** with a modern browser (Chrome, Edge, Safari, Firefox). Nothing needs to be installed on client devices.

---

## 2. First-Time Setup (Windows)

1. Extract the `RelayDrop` folder anywhere on your PC (for example, `C:\Users\YourName\RelayDrop\`).
2. **Allow Firewall Once** *(first time only)*: Right-click **`allow_firewall.bat`** and select **Run as administrator**.
   - Adds a Windows Firewall inbound rule for TCP port `8000` on Private and Domain networks so phones and other PCs can connect.
3. Double-click **`start.bat`**.
4. Choose your local domain name and port number when prompted:
   ```text
   Enter your local domain name [press Enter for 'relaydrop']:
   Enter port number [press Enter for '8000']:
   ```
   Type any short name (such as `teamdrop` or `homeshare`) and any port (`1`–`65535`), or press **Enter** on either prompt to keep your saved defaults (`relaydrop` and `8000`). Both choices are automatically saved to `config.json`.
5. Your browser opens automatically, and the top bar shows your active links:
   - **Local domain**: `http://relaydrop.local:8000`
   - **Direct Wi-Fi / LAN IP**: e.g., `http://192.168.0.109:8000`
   - Click any URL pill in the top header bar to copy it immediately. Use the moon/sun button on the right to switch between **Dark Mode** and **Light Mode**.

---

## 3. Step-by-Step Walkthroughs

### A. Quick Share (Home & Fast System-to-System Transfer)

Use **Quick Share** when moving files quickly between your own laptops or phones without filling out office fields.

![Quick Share UI Example](docs/images/02-quick-share-ui.svg)

1. Open the **Quick Share** tab.
2. Drag and drop one or more files into the upload zone (or click to browse).
3. *(Optional)* Set a **Sender Name**, **Keep Available For** window (`1h`, `24h`, `7d`), **Allowed Network** (`Both Wi-Fi & Wired LAN`, `Wi-Fi Only`, or `Wired LAN Only`), or check **One-time download** to wipe the file immediately after the first download.
4. Click **Upload & Generate Code**.
5. Share the generated code (e.g., `QCK-482K`), click **Copy Link**, or scan the **QR code** directly with a phone on the same Wi-Fi.

---

### B. Office Handoff (Document Submission)

Use **Office Handoff** when submitting documents that need reviewer sign-off and audit tracking.

1. Open the **Office Handoff** tab.
2. Enter your **Full Name**, **Employee ID**, and **Department** (required).
3. Select an **Urgency** (`Low`, `Normal`, `High`, `Urgent`), **Retention Window**, and optional summary note.
4. Attach your file(s) and click **Submit for Approval**.
5. Save the generated **Tracking ID** (e.g., `DOC-7K2P`). You can close your browser or shut down your laptop afterward—the files stay safely on the host PC until reviewed.

---

### C. Track & Download (Live Status & v2 Revisions)

Anyone with a Tracking ID—or anyone who scans the QR code—can check status, preview PDFs/images inline, download files, or submit revisions.

![Track & Download and Revision v2 Example](docs/images/03-office-approval-flow.svg)

1. Open the **Track & Download** tab, enter the Tracking ID (e.g., `DOC-7K2P`), and click **Look Up**.
2. The **3-step progress bar** shows the current stage (`Submitted` -> `Reviewer Queue / In Review` -> `Approved` or `Needs Revision`).
3. Click **Preview** to inspect PDFs/images directly in the browser, or **Download** to save the file.
4. **Submitting a v2 Revision**: If a reviewer marks the document **Needs Revision**, an amber **Upload Revised Version (v2)** panel appears automatically with the reviewer's comment. Attach the updated file(s), add a short change note, and click **Upload Revision**. Your Tracking ID stays the same and the status resets to `Pending`.

---

### D. Reviewer Queue (PIN Protected)

1. Open the **Reviewer Queue** tab.
2. Enter your **Reviewer Name** (optional; defaults to `Reviewer`) and the **Reviewer PIN** (default: `1234`, editable in `config.json`).
3. Filter submissions by **Mode**, **Status**, **Urgency**, or keyword search (Tracking ID, name, employee ID, department).
4. Click **Preview** or **Download** on the latest version, add a comment, and choose **In Review**, **Approve**, or **Needs Revision** (a comment is required for revisions).
5. Click **Export CSV Log** anytime to download `activity_log.csv`.

---

### E. Admin Console (All Tracks & Password Management)

The **Admin** tab gives you full visibility across both Home Quick Shares and Office Handoffs from any PC on the LAN.

![Admin Console Example](docs/images/04-admin-console-ui.svg)

1. Open the **Admin** tab and sign in with your credentials from `adminconfig.json` (default: **`admin`** / **`admin123`**).
2. View live KPIs (**Total Tracks**, **Office Docs**, **Quick Shares**, **Disk Used**) and browse every active upload in the table.
3. Click **Open** to jump straight into any track, **Delete** to permanently wipe its files from disk, or **Export CSV Log** to download the full audit trail.
4. **Change Admin Password**: Scroll to the **Admin Credentials** card, enter your current password and new password, and click **Update Admin Password**. RelayDrop stores the new password as a salted **PBKDF2-HMAC-SHA256** hash inside `adminconfig.json`.

---

## 4. Storage, Customization & Auto-Start

- **Where files live**: Inside `uploads\<TRACKING-ID>\` (each with a readable `meta.json` and its uploaded files), plus `activity_log.csv`. All data persists across laptop restarts.
- **Move uploads to another drive**: Edit `"upload_dir"` in `config.json` (for example, `"D:\\RelayDrop_Uploads"`) and restart `start.bat`.
- **Auto-start with Windows**: Press `Win + R` -> type `shell:startup` -> press **Enter** -> place a shortcut to `start.bat` inside that folder.

---

## 5. Troubleshooting

| Issue | Fix |
| :--- | :--- |
| Other devices cannot open the page | Right-click `allow_firewall.bat` -> **Run as administrator**, and verify both devices are on the same Wi-Fi/LAN (not Guest Wi-Fi with Client Isolation). |
| `.local` address does not open on an office PC | Some corporate routers block mDNS multicast (`224.0.0.251`). Use the direct Wi-Fi or LAN IP link shown in the console or header bar. |
| Old UI or login error on another PC | Press `Ctrl + F5` in that browser to force a fresh reload. |
| Forgot Admin password | Open `adminconfig.json` in Notepad, delete the `"admin_password_hash"` line, set `"admin_password": "newpass"`, and save. |
