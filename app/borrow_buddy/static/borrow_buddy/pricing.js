const listingForm = document.querySelector("[data-listing-pricing]");
const listingType = listingForm.elements.namedItem("listing_type");
const pricing = listingForm.elements.namedItem("pricing");

function setField(name, visible, required = false) {
    const control = listingForm.elements.namedItem(name);
    listingForm.querySelector(`[data-pricing-field="${name}"]`).hidden = !visible;
    control.disabled = !visible;
    control.required = visible && required;
}

function updatePricingFields() {
    const renting = listingType.value === "rent";
    const selling = listingType.value === "sell";
    const canSetDuration = listingType.value === "borrow" || renting;
    setField("pricing", renting, true);
    setField("price", selling || (renting && Boolean(pricing.value)), true);
    setField("period", renting && pricing.value === "periodic", true);
    setField("duration", canSetDuration);
    setField("duration_unit", canSetDuration);
}

listingType.addEventListener("change", updatePricingFields);
pricing.addEventListener("change", updatePricingFields);
window.addEventListener("pageshow", updatePricingFields);
updatePricingFields();
