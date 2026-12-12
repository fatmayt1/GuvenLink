const API = "/api/v1";
const state = { currentId: null, domain: null };
const $ = (id) => document.getElementById(id);

async function request(path, options = {}) {
    const response = await fetch(API + path, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || `İstek başarısız (${response.status})`);
    }
    return data;
}

const percent = (value) =>
    value === null || value === undefined ? "-" : `%${(value * 100).toFixed(1).replace(".", ",")}`;

const LABELS = { phishing: "Oltalama", legitimate: "Güvenilir", suspicious: "Şüpheli" };
const CLASSES = { phishing: "oltalama", legitimate: "guvenilir", suspicious: "supheli" };

function showError(message) {
    $("form-error").textContent = message;
    $("form-error").hidden = false;
}

function showSite(site) {
    $("site-known").hidden = true;
    $("site-warning").hidden = true;
    $("site-warning").replaceChildren();

    if (site.known) {
        $("site-known").textContent =
            `Bilinen site (Tranco popülerlik sırası: ${site.known.rank.toLocaleString("tr-TR")})`;
        $("site-known").hidden = false;
    }

    if (site.lookalike) {
        const target = site.lookalike.domain;
        const link = document.createElement("a");
        link.href = `https://${target}`;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.textContent = target;

        const text = document.createElement("span");
        text.textContent = site.lookalike.reason === "brand"
            ? "Dikkat: Bu adreste popüler bir sitenin adı geçiyor ama resmi adresi bu değil. Resmi adres: "
            : "Dikkat: Bu adres popüler bir siteye çok benziyor. Bunu mu demek istediniz? ";

        $("site-warning").append(text, link);
        $("site-warning").hidden = false;
    }
}

function showResult(prediction) {
    state.currentId = prediction.id;
    state.domain = prediction.site.domain || null;
    const verdict = prediction.site.lookalike ? "suspicious" : prediction.predicted_label;
    $("result").className = `kart ${CLASSES[verdict]}`;
    $("result").hidden = false;
    $("result-label").textContent = LABELS[verdict];
    $("result-prob").textContent = `Oltalama olasılığı: ${percent(prediction.probability)}`;
    $("result-url").textContent = prediction.url;
    $("page").classList.add("has-result");
    $("feedback-msg").textContent = "";
    document.querySelectorAll("[data-feedback]").forEach((b) => (b.disabled = false));
    showSite(prediction.site);
}

function showHistory(history) {
    if (history.total <= 1) {
        $("site-history").textContent = "Bu alan adı ilk kez sorgulanıyor.";
        return;
    }
    $("site-history").textContent = `Bu alan adı toplam ${history.total} kez sorgulandı.`;
}

function showReviews(summary) {
    const list = $("review-list");
    list.replaceChildren();

    if (!summary.rating.count) {
        $("review-summary").textContent = "Henüz yorum yok. İlk yorumu siz bırakın.";
        return;
    }

    const average = summary.rating.average.toFixed(1).replace(".", ",");
    $("review-summary").textContent = `Ortalama puan: ${average} / 5 (${summary.rating.count} yorum)`;

    summary.reviews.forEach((review) => {
        const item = document.createElement("li");

        const rating = document.createElement("b");
        rating.textContent = `${review.rating}/5`;

        const date = document.createElement("span");
        date.className = "soluk";
        date.textContent = " " + new Date(review.created_at + "Z").toLocaleDateString("tr-TR");

        item.append(rating, date);

        if (review.comment) {
            const comment = document.createElement("p");
            comment.textContent = review.comment;
            item.append(comment);
        }
        list.append(item);
    });
}

async function loadSite() {
    if (!state.domain) {
        $("community").hidden = true;
        $("site-history").textContent = "";
        return;
    }
    const summary = await request(`/sites/${encodeURIComponent(state.domain)}`);
    showHistory(summary.history);
    showReviews(summary);
    $("community").hidden = false;
}

function resetReviewForm() {
    $("review-rating").value = "";
    $("review-comment").value = "";
    $("review-msg").textContent = "";
}

async function submitUrl(event) {
    event.preventDefault();
    const url = $("url-input").value.trim();
    $("form-error").hidden = true;

    if (!url) {
        showError("Lütfen bir URL girin.");
        return;
    }

    $("submit-btn").disabled = true;
    $("submit-btn").textContent = "Kontrol ediliyor...";
    try {
        const prediction = await request("/predictions", {
            method: "POST",
            body: JSON.stringify({ url }),
        });
        showResult(prediction);
        resetReviewForm();
        loadSite().catch(console.error);
    } catch (error) {
        showError(error.message);
    } finally {
        $("submit-btn").disabled = false;
        $("submit-btn").textContent = "Kontrol Et";
    }
}

async function sendFeedback(event) {
    if (!state.currentId) return;
    const feedback = event.currentTarget.dataset.feedback;
    try {
        await request(`/predictions/${state.currentId}/feedback`, {
            method: "PATCH",
            body: JSON.stringify({ feedback }),
        });
        $("feedback-msg").textContent = "Teşekkürler, geri bildiriminiz kaydedildi.";
        document.querySelectorAll("[data-feedback]").forEach((b) => (b.disabled = true));
    } catch (error) {
        $("feedback-msg").textContent = error.message;
    }
}

async function submitReview(event) {
    event.preventDefault();
    if (!state.domain) return;
    const rating = Number($("review-rating").value);
    if (!rating) {
        $("review-msg").textContent = "Lütfen 1 ile 5 arasında bir puan seçin.";
        return;
    }

    $("review-btn").disabled = true;
    try {
        await request(`/sites/${encodeURIComponent(state.domain)}/reviews`, {
            method: "POST",
            body: JSON.stringify({ rating, comment: $("review-comment").value }),
        });
        resetReviewForm();
        $("review-msg").textContent = "Teşekkürler, yorumunuz eklendi.";
        await loadSite();
    } catch (error) {
        $("review-msg").textContent = error.message;
    } finally {
        $("review-btn").disabled = false;
    }
}

if ($("url-form")) {
    $("url-form").addEventListener("submit", submitUrl);
    $("review-form").addEventListener("submit", submitReview);
    document.querySelectorAll("[data-feedback]").forEach((b) => b.addEventListener("click", sendFeedback));
}
