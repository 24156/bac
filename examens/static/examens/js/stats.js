function initCharts(data) {
    const chartOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'bottom',
                labels: {
                    boxWidth: 12,
                    padding: 16,
                    font: { family: 'Inter', size: 12 }
                }
            }
        }
    };

    if (data.wilaya && data.wilaya.length > 0) {
        const ctx = document.getElementById('wilayaChart');
        if (ctx) {
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.wilaya.map(w => w.wilaya),
                    datasets: [
                        {
                            label: 'Total',
                            data: data.wilaya.map(w => w.total),
                            backgroundColor: 'rgba(26, 35, 126, 0.7)',
                            borderRadius: 4
                        },
                        {
                            label: 'Admis',
                            data: data.wilaya.map(w => w.admis),
                            backgroundColor: 'rgba(40, 167, 69, 0.7)',
                            borderRadius: 4
                        }
                    ]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        x: { grid: { display: false } },
                        y: { beginAtZero: true }
                    }
                }
            });
        }
    }

    if (data.decision && data.decision.length > 0) {
        const ctx = document.getElementById('decisionChart');
        if (ctx) {
            const colors = {
                'ADMIS': '#28a745',
                'AJOURNE': '#dc3545',
                'ABSENT': '#ffc107',
                'EXCLU': '#343a40'
            };
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.decision.map(d => d.decision || 'Non défini'),
                    datasets: [{
                        data: data.decision.map(d => d.total),
                        backgroundColor: data.decision.map(d => colors[d.decision] || '#6c757d'),
                        borderWidth: 0
                    }]
                },
                options: chartOptions
            });
        }
    }

    if (data.serie && data.serie.length > 0) {
        const ctx = document.getElementById('serieChart');
        if (ctx) {
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.serie.map(s => s.serie),
                    datasets: [{
                        label: 'Candidats',
                        data: data.serie.map(s => s.total),
                        backgroundColor: 'rgba(255, 143, 0, 0.7)',
                        borderRadius: 4
                    }]
                },
                options: {
                    ...chartOptions,
                    scales: {
                        x: { grid: { display: false } },
                        y: { beginAtZero: true }
                    }
                }
            });
        }
    }

    if (data.mention && data.mention.length > 0) {
        const ctx = document.getElementById('mentionChart');
        if (ctx) {
            const mentionColors = {
                'TB': '#28a745',
                'B': '#17a2b8',
                'AB': '#007bff',
                'P': '#ffc107',
                'AJ': '#dc3545',
                'NV': '#6c757d'
            };
            const mentionLabels = {
                'TB': 'Très Bien', 'B': 'Bien', 'AB': 'Assez Bien',
                'P': 'Passable', 'AJ': 'Ajourné', 'NV': 'Non Validé'
            };
            new Chart(ctx, {
                type: 'pie',
                data: {
                    labels: data.mention.map(m => mentionLabels[m.mention] || m.mention),
                    datasets: [{
                        data: data.mention.map(m => m.total),
                        backgroundColor: data.mention.map(m => mentionColors[m.mention] || '#6c757d'),
                        borderWidth: 0
                    }]
                },
                options: chartOptions
            });
        }
    }

    if (data.etablissement && data.etablissement.length > 0) {
        const ctx = document.getElementById('etablissementChart');
        if (ctx) {
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.etablissement.map(e => e.etablissement),
                    datasets: [
                        {
                            label: 'Total',
                            data: data.etablissement.map(e => e.total),
                            backgroundColor: 'rgba(26, 35, 126, 0.7)',
                            borderRadius: 4
                        },
                        {
                            label: 'Admis',
                            data: data.etablissement.map(e => e.admis),
                            backgroundColor: 'rgba(40, 167, 69, 0.7)',
                            borderRadius: 4
                        }
                    ]
                },
                options: {
                    ...chartOptions,
                    indexAxis: 'y',
                    scales: {
                        x: { beginAtZero: true },
                        y: { grid: { display: false } }
                    }
                }
            });
        }
    }
}
