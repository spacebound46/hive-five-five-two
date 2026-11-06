# Run Hive on your computer

Hive is a **paper trading** desk. It watches Bitcoin, Ethereum, and Solana and pretends to trade. It does **not** place real orders, and it never asks for an exchange password or API key.

You will do three things:

1. Install three free programs (Git, Python, and Node).
2. Copy the Hive folder onto your computer.
3. Start Hive. A page opens in your browser.

## 1. Install the programs

Install all three. If you already have them, skip to the next section.

### Git, so you can copy the project

The easiest way on Windows or Mac is **GitHub Desktop**:

1. Go to [https://desktop.github.com](https://desktop.github.com) and install it.
2. Open it and sign in to GitHub. Use the account that was invited to this private project.
3. If it asks you to sign in through the browser, that is normal.

On a Mac you can instead install Git from [https://git-scm.com/downloads](https://git-scm.com/downloads). The installer includes Git Credential Manager, which is the sign-in window.

On Ubuntu:

```bash
sudo apt update
sudo apt install -y git
```

### Python 3.13, 3.12, or 3.11

Hive does **not** use Python 3.15. If 3.15 is already installed, leave it. Install 3.13 as well. Hive looks for 3.13 first, then 3.12, then 3.11. Python 3.14 is only used if none of those are installed. Python 3.15 cannot install Hive: one of its libraries has no ready-made installer for 3.15, and building it by hand fails.

1. Go to [https://www.python.org/downloads/](https://www.python.org/downloads/).
2. Download **Python 3.13** (3.12 or 3.11 is also fine).
3. **Windows only:** on the first screen of the installer, check **Add python.exe to PATH**. Then click Install.

If you use the `py` launcher, Hive runs `py -3.13` (then 3.12, then 3.11). It also looks for a Python installed by `uv`.

Ubuntu, if you prefer the terminal:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
```

### Node.js 20 or newer

1. Go to [https://nodejs.org](https://nodejs.org).
2. Download the **20 LTS** button, or anything newer.
3. Run the installer and accept the defaults.

## 2. Copy Hive onto your computer

### Windows or Mac, with GitHub Desktop

1. Open GitHub Desktop.
2. Choose **File → Clone repository**.
3. Pick the **GitHub.com** tab and select `hive-five-five-two`. If you do not see it, your GitHub account does not have access yet.
4. Choose a folder you can find again, such as `Documents`, and clone.
5. Click **Show in Explorer** (Windows) or **Show in Finder** (Mac). That is the Hive folder. It contains a file named `start-hive.bat` or `start-hive.sh`.

### Terminal

```bash
git clone https://github.com/spacebound46/hive-five-five-two.git
cd hive-five-five-two
```

The first time, a window will ask you to sign in to GitHub. Sign in with the account that can see this private project. If the clone says "Authentication failed" or "Repository not found", that sign-in is the thing to fix. You do not need a password stored in the project.

### A desktop icon (Windows)

In the Hive folder, open PowerShell and run this once:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install-shortcut.ps1
```

That puts **Hive** and **Stop Hive** on your desktop. The desktop may be the normal one or the one inside OneDrive. The shortcut starts `start-hive.bat` with the Hive folder as its working folder. If start fails, the window stays open so you can read the message.

## 3. Start Hive

Close any old Hive window first. Then:

### Windows

Open the Hive folder. Double-click **`start-hive.bat`**.

If double-click does nothing, open PowerShell in that folder (Shift + right-click the folder background, then "Open PowerShell window here") and paste:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\start-hive.ps1
```

### Mac or Linux

Open Terminal, go to the Hive folder, and paste both lines:

```bash
cd hive-five-five-two
chmod +x start-hive.sh stop-hive.sh kill-hive.sh unkill-hive.sh
./start-hive.sh
```

The first start takes a few minutes. It installs Hive's tools, downloads public prices, and opens the desk. Later starts are faster. Coinbase does not sell 4-hour candles, so Hive downloads 1-hour, 6-hour, and daily bars. If you start Hive when it is already running, it does not start a second copy. It just opens the dashboard.

## What you should see

- A browser page at `http://127.0.0.1:5173`.
- The words **paper** or a live badge. You should **not** see a button that sends a real order. There isn't one.
- Bitcoin, Ethereum, and Solana charts, once the price download has finished.
- A panel for the paper account: pretend trades, a killswitch state, and notes from the signal voters.

The first hour may show an empty trade list. Hive only decides after a one-hour bar has closed. It then waits until the next hour, plus a few seconds, and decides again. That is normal.

Logs, if something looks wrong, are text files in the `logs` folder. `paper.log` is the trading loop. `serve.log` is the data page. `dashboard.log` is the website.

## Pause new trades

This does **not** turn the computer off. Hive keeps running, but it will not open a new paper trade.

### Windows

Double-click **`kill-hive.bat`**, or in PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\kill-hive.ps1
```

### Mac or Linux

```bash
./kill-hive.sh
```

The same command, if you are already in the Hive folder and the tools are installed:

```bash
.venv/bin/python -m hive kill --ledger data/ledger.sqlite
```

On Windows that Python path is `.venv\Scripts\python.exe`.

To allow new paper trades again:

```bash
./unkill-hive.sh
```

Windows: double-click is not set up for unkill. In PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\unkill-hive.ps1
```

## Stop everything

This closes the desk and the background programs. Your paper history stays in `data/ledger.sqlite`.

### Windows

Double-click **`stop-hive.bat`**, or:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\stop-hive.ps1
```

### Mac or Linux

```bash
./stop-hive.sh
```

Start again later with `start-hive.bat` or `./start-hive.sh`. You do not download the prices from scratch if they are already saved.

## If it stops and asks you to install something

Read the message in the window. It names the missing program and the exact page to install it from.

- "Python 3.11 or newer" means install Python from [python.org](https://www.python.org/downloads/) and, on Windows, check **Add python.exe to PATH**.
- "Node.js 20 or newer" means install Node from [nodejs.org](https://nodejs.org).
- "Could not download prices" means the internet request failed. Check the connection and run the starter again.
- "Repository not found" means GitHub sign-in, not a bug in Hive.

Hive never needs an exchange API key. If some other window asks for one, that window is not this project.
