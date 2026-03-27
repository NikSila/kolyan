# 413 Request Entity Too Large (character image upload)

Docker `frontend` already sets `client_max_body_size 20m`, but **the first nginx** (on the VM, in front of Docker) uses the default **1m** unless you override it.

## Fix on the VM (once)

Edit the site that proxies to `127.0.0.1:3000` (often `/etc/nginx/sites-available/kolyan` or the file certbot created):

Inside the `server { ... }` block for `kolyan.tech` / `www.kolyan.tech`, add **at the top** of the block:

```nginx
client_max_body_size 50m;
```

Then:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

## Verify

Upload should reach the app; if you still see 413, check that you edited the **active** vhost (the one that handles HTTPS for your domain), not only a disabled file.
