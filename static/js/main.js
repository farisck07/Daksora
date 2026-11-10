if (bookingForm) {

    bookingForm.addEventListener('submit', function (e) {

        const total = updatePriceSummary();

        const selectedPayment =
            document.querySelector('input[name="payment_method"]:checked');

        if (!selectedPayment || total <= 0) {

            e.preventDefault();

            if (paymentSuccess) {
                paymentSuccess.style.display = 'none';
            }

            if (paymentFailed) {

                paymentFailed.style.display = 'flex';

                paymentFailed.innerHTML = `
                    <i class="fas fa-times-circle"></i>
                    Please select valid room and booking dates.
                `;
            }

            return;
        }

        // PAY AT RESORT

        if (selectedPayment.value === 'pay_at_resort') {

            if (paymentFailed) {
                paymentFailed.style.display = 'none';
            }

            if (paymentSuccess) {

                paymentSuccess.style.display = 'flex';

                paymentSuccess.innerHTML = `
                    <i class="fas fa-check-circle"></i>
                    Booking confirmed successfully.
                    Payment will be collected at the resort.
                `;
            }

            return;
        }

        // UPI PAYMENT

        if (selectedPayment.value === 'upi') {

            e.preventDefault();

            if (paymentSuccess) {
                paymentSuccess.style.display = 'none';
            }

            if (paymentFailed) {

                paymentFailed.style.display = 'flex';

                paymentFailed.innerHTML = `
                    <i class="fas fa-times-circle"></i>
                    UPI payment is not verified yet.
                    Please connect a real payment verification gateway.
                `;
            }

            return;
        }

        // CARD PAYMENT

        if (selectedPayment.value === 'card') {

            const cardName =
                document.querySelector('[name="card_holder_name"]')?.value.trim();

            const cardNumber =
                document.querySelector('[name="card_number"]')?.value.trim();

            const cardExpiry =
                document.querySelector('[name="card_expiry"]')?.value.trim();

            const cardCvv =
                document.querySelector('[name="card_cvv"]')?.value.trim();

            // EMPTY CHECK

            if (!cardName || !cardNumber || !cardExpiry || !cardCvv) {

                e.preventDefault();

                if (paymentSuccess) {
                    paymentSuccess.style.display = 'none';
                }

                if (paymentFailed) {

                    paymentFailed.style.display = 'flex';

                    paymentFailed.innerHTML = `
                        <i class="fas fa-times-circle"></i>
                        Please fill all card payment details.
                    `;
                }

                return;
            }

            // CARD NUMBER LENGTH CHECK

            const cleanCardNumber =
                cardNumber.replace(/\s/g, '');

            if (cleanCardNumber.length < 16) {

                e.preventDefault();

                paymentFailed.style.display = 'flex';

                paymentFailed.innerHTML = `
                    <i class="fas fa-times-circle"></i>
                    Invalid card number.
                `;

                return;
            }

            // CVV CHECK

            if (cardCvv.length < 3) {

                e.preventDefault();

                paymentFailed.style.display = 'flex';

                paymentFailed.innerHTML = `
                    <i class="fas fa-times-circle"></i>
                    Invalid CVV number.
                `;

                return;
            }

            // BLOCK BOOKING UNTIL REAL PAYMENT

            e.preventDefault();

            if (paymentSuccess) {
                paymentSuccess.style.display = 'none';
            }

            if (paymentFailed) {

                paymentFailed.style.display = 'flex';

                paymentFailed.innerHTML = `
                    <i class="fas fa-times-circle"></i>
                    Card details entered successfully,
                    but payment gateway is not connected yet.
                    Booking cannot confirm until payment verification is completed.
                `;
            }

            return;
        }

    });

}