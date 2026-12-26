# nemo-empty-network

A small [Nemo](https://github.com/linuxmint/nemo) extension that replaces the blank `network:///` folder with a Nautilus-style empty page: an icon, a "No Known Connections" message and an address field.

![Nemo showing "No Known Connections" in the Network folder](screenshot.png)

- The page disappears as soon as a computer is found, and comes back if the list is empty again.
- An address typed without a scheme is opened as `smb://`. `sftp://`, `ftp://` and other addresses work as typed.
- The message uses the Nautilus translations when Nautilus is installed, and English otherwise.

It only changes what Nemo shows. It does not discover computers by itself.

## Requirements

- Nemo with [`nemo-python`](https://github.com/linuxmint/nemo-extensions) (GTK 3).

Tested with Nemo 6.8.7 on Fedora 45.

## Install

```sh
git clone https://github.com/llvasconcellos2/nemo-empty-network.git
mkdir -p ~/.local/share/nemo-python/extensions
cp nemo-empty-network/empty_network.py ~/.local/share/nemo-python/extensions/
nemo -q
```

`nemo -q` closes every Nemo window, so wait for running copies to finish. Then open Nemo again and go to **Network**.

## Uninstall

```sh
rm ~/.local/share/nemo-python/extensions/empty_network.py
nemo -q
```

## My computer does not show up

Nemo lists what GVfs finds. For Windows computers:

- On Linux, install `gvfs-smb` and `wsdd`, with a GVfs version that supports WS-Discovery.
- On Windows, set the network as **Private** and turn on **Network discovery**. File sharing is a separate option, so a computer can accept connections and still not be listed.

## License

[MIT](LICENSE)
