package com.stripe.interview;

public record Card(String cardId, String name, String condition, int qtyOwned) {
    /*
    public <return type> getIdParts() {
        // Return the set code, collector number, and finish
    }
    */
}
