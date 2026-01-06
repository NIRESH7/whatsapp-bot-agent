# Ngrok Setup Instructions

It looks like you found your **Auth Token** (the password), but we still need to generate the **Tunnel URL**.

### Step 1: Authenticate
In your terminal, copy and run the command shown in your screenshot. It looks like this:
```bash
ngrok config add-authtoken 36K43Bqh2b1... (rest of your token)
```
*This logs you in.*

### Step 2: Start the Tunnel
Run this command to make your bot visible to the internet:
```bash
ngrok http 8000
```

### Step 3: Get the URL
Look for the line that says **Forwarding**. It will look like this:
`Forwarding                    https://1234-56-78.ngrok-free.app -> http://localhost:8000`

**Copy the `https://...` address.**
That is the URL you need to give to me (or paste into Facebook).
