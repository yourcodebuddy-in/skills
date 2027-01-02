function openUpgradeModal() {
  const dlg = document.getElementById("upgrade-dialog");
  if (dlg && !dlg.open) dlg.showModal();
}

document.getElementById("close-upgrade")?.addEventListener("click", () => {
  document.getElementById("upgrade-dialog")?.close();
});
