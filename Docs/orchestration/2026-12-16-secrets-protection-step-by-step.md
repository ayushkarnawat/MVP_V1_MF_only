# Protect the secrets file: step by step (owner, laptop, about 30 minutes)

**What this protects.** On your laptop, `C:\Users\Ayush\unifolio-secrets\` holds `ls-redesign-mf-release-secrets-2026-12-04.env` (plain text) and `protect-secrets.ps1`. The file holds the six secrets of the MF release. The one that matters most is `VAULT_MASTER_KEY`: lose it and every stored Vault document is gone for ever; leak it together with a database copy and every document can be read.
**Why the folder is not in git:** it holds secrets, so it never goes to GitHub. Only the script's description lives in the docs.
**What I cannot do for you:** type your passphrase, turn on BitLocker (needs administrator rights) or handle your password manager. Everything else below is exact.

## Part A. Check and turn on BitLocker (disk encryption)
1. Press Start, type **Manage BitLocker**, open it.
2. Look at drive **C:**.
   - It says **BitLocker on**: go to Part B.
   - It says **BitLocker off**: click **Turn on BitLocker**.
   - The option is missing or greyed out: this laptop is managed by an organisation or lacks the feature. Ask whoever manages it, and tell me; then Part B still protects the file.
3. When it asks where to save the recovery key, choose **Save to a file** (a text file, save it to the Desktop for a minute) or **Print**. Do not save it only on this laptop.
4. Copy the key text into your **password manager** as a new item called `Laptop BitLocker recovery key`. Then delete the Desktop file.
5. Choose **Encrypt used disk space only** (fast) and **New encryption mode**, then **Start encrypting**. You can keep working; it can take about an hour. Restart if it asks.
6. Check later: Manage BitLocker again; C: shows **BitLocker on**.

## Part B. Make the encrypted copy
1. Open **PowerShell** as yourself (normal window, not administrator).
2. Run this one line (copy it exactly):
```powershell
powershell -ExecutionPolicy Bypass -File C:\Users\Ayush\unifolio-secrets\protect-secrets.ps1
```
3. It asks for a **passphrase twice** (typed text does not show). Choose **four or five unrelated words** (for example, not a quote or lyric), at least 25 characters.
4. **Before** you press Enter the second time, put that passphrase into your password manager as an item called `Unifolio secrets file passphrase`. Do not store it in the same place as the encrypted file.
5. It prints `Encrypted copy: ...secrets-2026-12-04.env.gpg` and a **SHA-256** line. Copy the SHA-256 into the same password manager item (it proves the file is not damaged later).
6. If it says the `.gpg` file already exists, you ran it before: move that file away first, then run again. It never overwrites.

## Part C. Prove the copy opens
Run this (it asks for the passphrase and prints only the **names** of the secrets, never the values):
```powershell
wsl -e bash -c "gpg --decrypt '/mnt/c/Users/Ayush/unifolio-secrets/ls-redesign-mf-release-secrets-2026-12-04.env.gpg' | cut -d= -f1"
```
You should see six lines such as `VAULT_MASTER_KEY`. If you see an error, do not delete anything; tell me.

## Part D. Store the copies in different places
- **Encrypted `.gpg` file** -> copy it to (1) an offline **USB stick** kept somewhere other than the laptop bag, and (2) as an **attachment in the password manager**.
- **Passphrase** -> only in the password manager (and, if you like, written on paper in a safe place). **Never in the same place as the `.gpg` file** except the password manager attachment, which is itself locked by your master password.
- **BitLocker recovery key** -> password manager.

## Part E. Delete the plain file, only when all of this is true
- BitLocker shows **on** for C:.
- Part C opened the encrypted copy.
- The `.gpg` file is on the USB stick **and** in the password manager.
Then delete `ls-redesign-mf-release-secrets-2026-12-04.env` from `C:\Users\Ayush\unifolio-secrets\` and empty the Recycle Bin. The live server keeps its own copy of these secrets; nothing on the server changes.

## If something goes wrong
- Forgot the passphrase **and** deleted the plain file: the six secrets must be regenerated on the server. The Vault master key cannot be regenerated without losing stored documents, so do not delete the plain file until Part C works.
- Laptop lost: the encrypted copy, USB stick and password manager still hold everything; BitLocker stops anyone reading the disk.
