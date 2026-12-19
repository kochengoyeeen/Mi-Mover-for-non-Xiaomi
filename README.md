# Mi Mover AOSP Enablement

Modul KernelSU / KernelSU Next / Magisk / APatch untuk menjalankan **Mi Mover**
(`com.miui.huanji`) di HP **non-Xiaomi** (AOSP, Samsung One UI, dll.).

> ⚠️ **Status: eksperimental.** Izin `BACKUP` sudah ter-grant dan aplikasi sudah
> bisa dibuka (diuji di Samsung, Android 16, KernelSU Next). Transfer data
> end-to-end (Old/New) **belum terkonfirmasi** berfungsi. Laporkan hasilnya lewat Issues.

## Yang *tidak* ada di repo ini

APK Mi Mover adalah software milik Xiaomi, jadi **tidak disertakan**. Kamu harus
menyediakan APK aslinya sendiri (`.gitignore` sudah memblokir `*.apk`). Repo ini
hanya berisi template modul dan skrip yang menambal APK milikmu.

## Apa yang dilakukan modul

| Masalah di non-Xiaomi | Perbaikan |
|---|---|
| Dialog *"Can't use Mi Mover because the backup service isn't available"* — izin `android.permission.BACKUP` tidak diberikan | Menempatkan app sebagai **priv-app** + whitelist izin privileged lengkap (`privapp-permissions-mimover.xml`) |
| Crash `UnsatisfiedLinkError: libmmkv.so not found` — app di `/system` tidak mengekstrak library native | Library `arm64-v8a` diekstrak dan disertakan di `lib/arm64/` |
| Crash `NoSuchMethodError: IBackupManager.hasBackupPassword()` — method dihapus dari Android baru | APK di-patch agar panggilan itu selalu mengembalikan `false` |
| Rebuild resource gagal (atribut privat Xiaomi) | Dua atribut di `LockPatternStyle` dibuang saat build |
| Tombol **New** crash (`NumberFormatException` di `NetworkUtils.y`), Old tidak menemukan hotspot — `libmitransfer_lr.so` memeriksa tanda tangan APK Xiaomi, sedangkan APK hasil build ditandatangani ulang | Dua fungsi pengecekan di `libmitransfer_lr.so` (arm64) ditambal agar selalu `true` (`tools/patch_native.py`) |

## Build

Butuh: `java` (17+), `python3`, `unzip`, `zip`, `curl`.

```bash
git clone https://github.com/<user>/mi-mover-aosp-module
cd mi-mover-aosp-module
bash tools/build.sh /path/ke/MiMover.apk
# hasil: dist/mi-mover-aosp-module-vX.Y.zip
```

Skrip mengunduh `apktool` dan `uber-apk-signer` sendiri. APK hasil build
ditandatangani dengan **kunci debug**, bukan tanda tangan Xiaomi — untuk priv-app
di modul ini hal itu tidak masalah.

Tanpa PC: jalankan workflow **Build module** di tab *Actions*, isi `apk_url` dengan
link langsung ke APK aslimu, lalu unduh artifact-nya. (Pakai repo **private** atau
link yang tidak publik; jangan mengunggah APK Xiaomi ke repo publik.)

> Skrip di-test dengan Mi Mover versi `4.6.2.4` (patch native hanya untuk library arm64 versi itu; ROM 32-bit tidak ditambal). Versi lain bisa gagal di langkah
> patch (skrip akan berhenti dengan pesan error, bukan menghasilkan modul rusak).

## Pasang

1. **KernelSU / KernelSU Next:** pasang satu **metamodule** (mis. `meta-overlayfs`;
   alternatif: magic mount, hybrid mount, mountify) dan reboot. Tanpa metamodule
   yang aktif, folder `system/` modul tidak di-mount. Magisk dan APatch tidak butuh langkah ini
   (APatch versi baru juga memakai metamodule).
2. Hapus Mi Mover yang terpasang sebagai app biasa, kalau ada:
   `adb shell pm uninstall com.miui.huanji` — salinan di `/data/app` mengalahkan
   salinan priv-app dari modul.
3. Pasang `mi-mover-aosp-module-*.zip` lewat manager, lalu reboot.
4. `adb shell pm clear com.miui.huanji`, lalu buka Mi Mover.

## Verifikasi

```bash
adb shell ls /system/priv-app/MiMover/lib/arm64
adb shell dumpsys package com.miui.huanji | grep -iE "codePath|PRIVILEGED|android.permission.BACKUP"
```

Harus terlihat: `codePath=/system/priv-app/MiMover`, flag `PRIVILEGED`, dan
`android.permission.BACKUP: granted=true`. (Windows: ganti `grep -iE` dengan
`findstr /i`.)

## Troubleshooting

| Gejala | Kemungkinan penyebab |
|---|---|
| `dumpsys` menunjukkan `codePath=/data/app/...` | Ada salinan app biasa → `pm uninstall com.miui.huanji`, reboot |
| `ls /system/priv-app` tidak memuat `MiMover` | Modul tidak ter-mount → pasang/ganti metamodule, lalu pasang ulang modul |
| `BACKUP granted=false` padahal `PRIVILEGED` | Whitelist tidak terbaca; cek `logcat \| grep -i privapp` |
| Crash lain | `adb logcat -c`, ulangi kejadian, `adb logcat -d -b crash` → buka Issue |

Android lain dapat menghapus method API lain yang dipakai app. Kalau muncul
`NoSuchMethodError` baru, sertakan lognya di Issue.

## Struktur

```
module/                 template modul (tanpa APK & library)
tools/build.sh          decode → patch → rebuild → sign → kemas zip
tools/patch_smali.py    patch hasBackupPassword + atribut style privat
tools/patch_native.py   nonaktifkan cek tanda tangan di libmitransfer_lr.so (arm64)
.github/workflows/      build manual di GitHub Actions
```

## Lisensi

Skrip dan template: MIT (lihat `LICENSE`). Mi Mover © Xiaomi, tidak termasuk.
