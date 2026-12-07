document.addEventListener("click", (event) => {
    if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        return;
    }
    const trigger = event.target.closest("[data-delete-dialog]");
    if (!trigger) {
        return;
    }
    const dialog = document.getElementById(trigger.dataset.deleteDialog);
    if (typeof dialog?.showModal === "function") {
        event.preventDefault();
        dialog.showModal();
    }
});
