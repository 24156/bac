let searchTimeout = null;

document.addEventListener('DOMContentLoaded', function() {
    const searchForm = document.getElementById('searchForm');
    if (!searchForm) return;

    const inputs = searchForm.querySelectorAll('input, select');
    inputs.forEach(input => {
        input.addEventListener('change', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(doSearch, 300);
        });
    });

    const textInputs = searchForm.querySelectorAll('input[type="text"], input[type="number"]');
    textInputs.forEach(input => {
        input.addEventListener('keyup', function(e) {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(doSearch, 500);
        });
    });
});

function doSearch() {
    const form = document.getElementById('searchForm');
    const formData = new FormData(form);
    const params = new URLSearchParams(formData);
    params.set('page', '1');

    showLoading(true);

    fetch(window.location.pathname + '?' + params.toString(), {
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        const container = document.getElementById('resultsContainer');
        const count = document.getElementById('resultCount');
        const pagination = document.getElementById('paginationNav');

        if (container) container.innerHTML = data.html;
        if (count) count.textContent = data.total + ' résultat(s) trouvé(s)';

        if (pagination) {
            let html = '<ul class="pagination justify-content-center">';
            if (data.has_prev) {
                html += `<li class="page-item"><a class="page-link" href="#" onclick="goToPage(${data.page - 1})">Précédent</a></li>`;
            }
            for (let i = 1; i <= data.total_pages; i++) {
                if (i === data.page) {
                    html += `<li class="page-item active"><span class="page-link">${i}</span></li>`;
                } else if (i > data.page - 3 && i < data.page + 3) {
                    html += `<li class="page-item"><a class="page-link" href="#" onclick="goToPage(${i})">${i}</a></li>`;
                }
            }
            if (data.has_next) {
                html += `<li class="page-item"><a class="page-link" href="#" onclick="goToPage(${data.page + 1})">Suivant</a></li>`;
            }
            html += '</ul>';
            pagination.innerHTML = html;
        }

        showLoading(false);
    })
    .catch(error => {
        console.error('Search error:', error);
        showLoading(false);
    });
}

function goToPage(page) {
    const form = document.getElementById('searchForm');
    const pageInput = document.createElement('input');
    pageInput.type = 'hidden';
    pageInput.name = 'page';
    pageInput.value = page;
    form.appendChild(pageInput);
    doSearch();
    form.removeChild(pageInput);
}
