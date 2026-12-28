// Getar pendek dua kali untuk peringatan stok. Didukung Chrome di Android;
// Safari di iPhone tidak menyediakan getar, jadi di sana hanya pesannya yang tampil.
export function vibrateAlert() {
  if (typeof navigator !== 'undefined' && 'vibrate' in navigator) navigator.vibrate([200, 100, 200]);
}
