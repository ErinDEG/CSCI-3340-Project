const listingForm = document.querySelector("[data-listing-pricing]");
const pricing = listingForm.elements.namedItem("pricing");
const price = listingForm.elements.namedItem("price");
const period = listingForm.elements.namedItem("period");
const priceField = listingForm.querySelector('[data-pricing-field="price"]');
const periodField = listingForm.querySelector('[data-pricing-field="period"]');

function updatePricingFields() {
    const needsPrice = pricing.value === "fixed" || pricing.value === "periodic";
    const needsPeriod = pricing.value === "periodic";

    priceField.hidden = price.disabled = !needsPrice;
    price.required = needsPrice;
    periodField.hidden = period.disabled = !needsPeriod;
    period.required = needsPeriod;
}

pricing.addEventListener("change", updatePricingFields);
window.addEventListener("pageshow", updatePricingFields);
updatePricingFields();
