import time
import random

class JaringanKomunikasi:
    """Mengontrol konektivitas antar node dan mensimulasikan partisi jaringan"""
    def __init__(self, node_ids):
        self.node_ids = node_ids
        # Menampung daftar node yang terisolasi
        self.terisolasi = set()

    def buat_partisi(self, node_id):
        self.terisolasi.add(node_id)
        print(f"\n[NETWORK EVENT] NETWORK PARTITION: {node_id} terputus dari klaster!")

    def pulihkan_partisi(self, node_id):
        if node_id in self.terisolasi:
            self.terisolasi.remove(node_id)
            print(f"\n[NETWORK EVENT] NETWORK HEALED: {node_id} tersambung kembali.")

    def ambil_node_aktif(self, dari_node_id):
        """Mengembalikan node mana saja yang bisa dihubungi oleh sebuah node"""
        if dari_node_id in self.terisolasi:
            # Jika node itu sendiri terisolasi, ia hanya bisa melihat dirinya sendiri
            return [dari_node_id]
        # Jika tidak terisolasi, ia bisa melihat semua node yang tidak terisolasi
        return [nid for nid in self.node_ids if nid not in self.terisolasi]


class NodeTerdistribusi:
    def __init__(self, node_id, jaringan, total_nodes):
        self.node_id = node_id
        self.jaringan = jaringan
        self.total_nodes = total_nodes
        self.storage = {}
        # Metadata untuk resolusi konflik pada model AP (menggunakan timestamp)
        self.timestamps = {} 

    def write_cp(self, key, value):
        """Strategi CP: Mengutamakan Konsistensi Berbasis Kuorum Mayoritas"""
        node_terhubung = self.jaringan.ambil_node_aktif(self.node_id)
        kuorum_minimal = (self.total_nodes // 2) + 1
        
        print(f"[{self.node_id} - CP Mode] Memeriksa kuorum... Node terjangkau: {node_terhubung}")
        
        if len(node_terhubung) >= kuorum_minimal:
            # Kuorum terpenuhi, tulis data ke semua node yang bisa dijangkau
            for nid in node_terhubung:
                cluster_nodes[nid].storage[key] = value
            print(f"[✓ SUCCESS] Data '{key}: {value}' berhasil ditulis ke kuorum ({len(node_terhubung)}/{self.total_nodes} Node).")
            return True
        else:
            # Kuorum gagal, korbankan AVAILABILITY demi mencegah inkonsistensi
            print(f"[X REJECTED] Operasi Gagal! Kuorum tidak terpenuhi ({len(node_terhubung)}/{kuorum_minimal} diperlukan).")
            raise RuntimeError("CRITICAL ERROR: Mayoritas klaster hilang. Menolak operasi penulisan data!")

    def write_ap(self, key, value):
        """Strategi AP: Mengutamakan Ketersediaan dengan Eventual Consistency"""
        print(f"[{self.node_id} - AP Mode] Menerima operasi write secara lokal...")
        
        # Selalu terima penulisan data secara lokal (Mengutamakan Availability)
        ts = time.time()
        self.storage[key] = value
        self.timestamps[key] = ts
        
        # Coba replikasi secara optimis ke node yang bisa dijangkau saat ini
        node_terhubung = self.jaringan.ambil_node_aktif(self.node_id)
        for nid in node_terhubung:
            if nid != self.node_id:
                cluster_nodes[nid].storage[key] = value
                cluster_nodes[nid].timestamps[key] = ts
                
        print(f"[✓ SUCCESS] Data '{key}: {value}' diterima secara lokal. Direplikasi ke: {[n for n in node_terhubung if n != self.node_id]}")
        return True

    def read(self, key):
        """Membaca data dari node ini"""
        return self.storage.get(key, "N/A (Kosong)")


def tampilkan_status_klaster(key):
    """Fungsi pembantu untuk mengaudit isi data di seluruh server"""
    print("\n" + "-"*50)
    print(f"AUDIT DATA UNTUK KUNCI: '{key}'")
    print("-"*50)
    for nid, node in cluster_nodes.items():
        status = "TERISOLASI" if nid in jaringan_simulasi.terisolasi else "ONLINE"
        print(f"  Node {nid} ({status:10}) -> Nilai Data: {node.read(key)}")
    print("-"*50 + "\n")


# =====================================================================
# SKENARIO EKSEKUSI PENGUJIAN
# =====================================================================
if __name__ == "__main__":
    node_ids = ["Node-A", "Node-B", "Node-C"]
    total_nodes = len(node_ids)

    # -----------------------------------------------------------------
    # Skenario 1: Pengujian Karakteristik CP (Consistency + Partition)
    # -----------------------------------------------------------------
    print("="*24 + " MULTI-NODE SIMULATION: CP MODE " + "="*24)
    jaringan_simulasi = JaringanKomunikasi(node_ids)
    cluster_nodes = {nid: NodeTerdistribusi(nid, jaringan_simulasi, total_nodes) for nid in node_ids}

    print("\n[Fase 1] Kondisi Normal (Semua Node Terhubung)")
    cluster_nodes["Node-A"].write_cp("saldo", "Rp 5.000.000")
    tampilkan_status_klaster("saldo")

    print("[Fase 2] Terjadi Masalah Jaringan (Node-A Terisolasi dari Klaster)")
    jaringan_simulasi.buat_partisi("Node-A")
    
    print("\n[Fase 3] Uji Coba Penulisan ke Node yang Terisolasi")
    try:
        # Mencoba menulis ke Node-A yang sedang terputus
        cluster_nodes["Node-A"].write_cp("saldo", "Rp 7.500.000")
    except RuntimeError as e:
        print(f"\n[ANALISIS CP]: Sistem berhasil menangkap error -> {e}")
        print("Keseimpulan: Model CP memblokir transaksi agar data tidak pecah/berbeda.")

    tampilkan_status_klaster("saldo")


    # -----------------------------------------------------------------
    # Skenario 2: Pengujian Karakteristik AP (Availability + Partition)
    # -----------------------------------------------------------------
    print("\n" + "="*24 + " MULTI-NODE SIMULATION: AP MODE " + "="*24)
    jaringan_simulasi = JaringanKomunikasi(node_ids)
    cluster_nodes = {nid: NodeTerdistribusi(nid, jaringan_simulasi, total_nodes) for nid in node_ids}

    print("\n[Fase 1] Kondisi Normal (Semua Node Terhubung)")
    cluster_nodes["Node-A"].write_ap("status_user", "Aktif")
    tampilkan_status_klaster("status_user")

    print("[Fase 2] Terjadi Masalah Jaringan (Node-A Terisolasi dari Klaster)")
    jaringan_simulasi.buat_partisi("Node-A")

    print("\n[Fase 3] Uji Coba Penulisan ke Node yang Terisolasi")
    # Node-A akan tetap menerima perubahan data meskipun ia sendirian
    cluster_nodes["Node-A"].write_ap("status_user", "Sedang Berlibur")
    
    print("\n[ANALISIS AP]: Sistem tetap berjalan (100% Available) tanpa melempar error.")
    print("Efek Samping (Inkonsistensi): Lihat status audit di bawah, data Node-A berbeda dengan Node-B dan C!")
    tampilkan_status_klaster("status_user")

    print("[Fase 4] Pemulihan Jaringan & Resolusi Konflik (Gossip/Sinkronisasi)")
    jaringan_simulasi.pulihkan_partisi("Node-A")
    
    # Simulasi background synchronization (Last-Write-Wins berdasarkan timestamp terbaru)
    print("[Sync] Menjalankan rekonsiliasi data otomatis...")
    ts_terbaru = cluster_nodes["Node-A"].timestamps["status_user"]
    nilai_terbaru = cluster_nodes["Node-A"].storage["status_user"]
    
    for nid in node_ids:
        cluster_nodes[nid].storage["status_user"] = nilai_terbaru
        cluster_nodes[nid].timestamps["status_user"] = ts_terbaru

    print("\n[Hasil Akhir] Data akhirnya konsisten kembali (Eventual Consistency) setelah jaringan pulih.")
    tampilkan_status_klaster("status_user")