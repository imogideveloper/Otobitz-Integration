# HRMS versi Otoexpert (app HRXpert)

Branch `hrms` di repo Otobitz-Integration ini **bukan** kode otobitz_integration. Isinya app
**Frappe HR (hrms)** lengkap yang dipakai di `apps/hrms`, ditambah tampilan app mobile HRXpert
untuk Otoexpert. Rincian fitur: `plan-hrms-mobile-ui.md` di folder proyek.

## Susunan commit

1. `hrms-frappe-v16.20.1` (tag): salinan murni frappe/hrms v16.20.1, commit `6f5ac24`, sama
   persis dengan prod per 2026-12-02. Tanpa riwayat Frappe, karena clone server shallow.
2. Di atasnya: perubahan Otoexpert. Hanya `frontend/` (source app) dan ikon `hrms/public/manifest/`.
   Kode Python HRMS tidak diubah.

Backend app (API, workflow cuti/lembur, notifikasi, geofence) ada di **imogi_payroll**
(branch `otoexpert`). Keduanya harus dideploy bersama.

## Deploy ke server (apps/hrms)

```bash
cd ~/frappe-bench/apps/hrms
git remote add otoexpert https://github.com/imogideveloper/Otobitz-Integration.git   # sekali saja
git fetch otoexpert hrms
git checkout -B otoexpert-hrms otoexpert/hrms
cd ~/frappe-bench
bench --site <site> migrate          # patch imogi_payroll (workflow cuti, field lokasi, dll.)
bench build --app hrms               # membangun app HRXpert dari frontend/ (node + yarn)
bench --site <site> clear-cache
sudo supervisorctl restart all       # sesuaikan nama grup proses
```

Kembali ke HRMS asli: `git checkout <commit-sebelumnya>` lalu `bench build --app hrms`.

## Update versi HRMS dari Frappe (tanpa patch manual)

```bash
cd apps/hrms
git fetch --depth=1 upstream <commit-versi-baru>
# salinan murni versi baru, induknya tag versi lama, sehingga git tahu titik pisahnya
NEW=$(git commit-tree FETCH_HEAD^{tree} -p hrms-frappe-v16.20.1 -m "frappe/hrms <versi-baru>")
git tag hrms-frappe-<versi-baru> $NEW
git checkout otoexpert-hrms && git merge hrms-frappe-<versi-baru>
# selesaikan bentrok bila ada (git menunjuk baris persisnya), lalu push ke branch hrms
git push otoexpert otoexpert-hrms:hrms hrms-frappe-<versi-baru>
```
