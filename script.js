
document.addEventListener("DOMContentLoaded", function () {

    // AUTOMATICALLY SET TODAY'S DATE
    const dateInput = document.getElementById("transactionDate");

    if (dateInput && !dateInput.value) {
        const today = new Date();
        const localDate = new Date(
            today.getTime() - today.getTimezoneOffset() * 60000
        ).toISOString().split("T")[0];

        dateInput.value = localDate;
    }

    // DASHBOARD EXPENSE PIE CHART
    const expenseCanvas = document.getElementById("expenseChart");

    if (expenseCanvas && window.expenseLabels) {
        new Chart(expenseCanvas, {
            type: "doughnut",
            data: {
                labels: window.expenseLabels,
                datasets: [{
                    data: window.expenseValues,
                    backgroundColor: [
                        "#2563eb",
                        "#16a34a",
                        "#f59e0b",
                        "#ef4444",
                        "#8b5cf6",
                        "#06b6d4",
                        "#ec4899"
                    ],
                    borderWidth: 2
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }
        });
    }

    // REPORT CATEGORY CHART
    const pieCanvas = document.getElementById("reportPieChart");

    if (pieCanvas && window.reportLabels) {
        new Chart(pieCanvas, {
            type: "pie",
            data: {
                labels: window.reportLabels,
                datasets: [{
                    data: window.reportValues,
                    backgroundColor: [
                        "#2563eb",
                        "#16a34a",
                        "#f59e0b",
                        "#ef4444",
                        "#8b5cf6",
                        "#06b6d4",
                        "#ec4899"
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }
        });
    }

    // MONTHLY INCOME VS EXPENSE CHART
    const monthlyCanvas = document.getElementById("monthlyChart");

    if (monthlyCanvas && window.monthLabels) {
        new Chart(monthlyCanvas, {
            type: "bar",
            data: {
                labels: window.monthLabels,
                datasets: [
                    {
                        label: "Income",
                        data: window.monthIncome,
                        backgroundColor: "#16a34a"
                    },
                    {
                        label: "Expenses",
                        data: window.monthExpenses,
                        backgroundColor: "#ef4444"
                    }
                ]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }

});
