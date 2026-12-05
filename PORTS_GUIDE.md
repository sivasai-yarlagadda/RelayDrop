# RelayDrop — Port Selection & Free-Port Guide (Windows)

Choosing the right TCP port keeps RelayDrop running smoothly across your home Wi-Fi, office Ethernet LAN, and modern web browsers (Chrome, Brave, Edge, Firefox).

---

## 1. Best Safe Ports for RelayDrop

These high, non-privileged ports never require Administrator rights, are allowed by all browsers, and rarely clash with Windows services:

| Range / Ports | Recommended Use | Notes |
| :--- | :--- | :--- |
| **`8000`, `8080`, `8081`, `8088`** | Default single or dual setup | Standard local web-app ports; easy to remember |
| **`7070`, `7080`, `7777`** | Clean Windows alternatives | Rarely used by Windows or dev frameworks |
| **`8888`, `9000`, `9090`** | High-port alternatives | Great if `8000` or `8080` is already busy |
| **`1517`, `3030`, `5050`** | Custom ports | Safe unless another dev server uses them |

**Recommended Pairs for Docker Dual Simultaneous Mode (Home + Office):**
- **Home:** `8000` &nbsp;|&nbsp; **Office:** `8080` *(default)*
- **Home:** `7070` &nbsp;|&nbsp; **Office:** `7080`

---

## 2. Ports to Avoid

- **`1`–`1023` (System / Privileged Ports):** Reserved for OS protocols (`80` HTTP, `443` HTTPS, `445` Windows SMB, `53` DNS). Often blocked or require Administrator privileges.
- **Browser-Blocked Unsafe Ports (`ERR_UNSAFE_PORT`):** Modern browsers (Chrome, Brave, Edge, Firefox) **permanently block** these ports for security—even if Python is running normally:
  - **`6000`** (X11)
  - **`6665`–`6669`**, **`6697`** (IRC — e.g., `6666` triggers `ERR_UNSAFE_PORT`)
  - **`4045`**, **`5060`–`5061`** (SIP), **`10080`** (Amanda)
  - **`1719`**, **`1720`**, **`1723`**, **`2049`**
- **`49152`–`65535` (Ephemeral Range):** Windows dynamically assigns these temporary ports to outgoing apps.

---

## 3. How to Check Free & Used Ports on Windows

### Check if a specific port (e.g., `8000`) is already in use
Open **Command Prompt** and run:

```cmd
netstat -ano | findstr :8000
```

- **No output** → Port `8000` is **free** and ready to use!
- **Shows `LISTENING`** → Another app is using it (the last column is the Process ID / PID).

### Find which app owns a busy port (PowerShell)

```powershell
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Select-Object LocalAddress, LocalPort, State, OwningProcess
```

### Check Windows Hyper-V / Docker reserved port ranges
When Docker Desktop or WSL 2 is installed, Windows reserves blocks of ports that apps cannot bind to. View them with:

```cmd
netsh interface ipv4 show excludedportrange protocol=tcp
```

Pick any port **outside** those listed start–end ranges.

---

## 4. Remember Windows Firewall

Whenever you pick a new port for teammates or phones on your Wi-Fi/LAN, allow it once by right-clicking **`allow_firewall.bat`** -> **Run as administrator** and entering that port number.
