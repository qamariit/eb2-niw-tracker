document.addEventListener("DOMContentLoaded", function () {
  var canvas = document.getElementById("gap-chart");
  if (!canvas || typeof Chart === "undefined") return;

  var labels = [];
  var values = [];
  try {
    labels = JSON.parse(canvas.getAttribute("data-labels") || "[]");
    values = JSON.parse(canvas.getAttribute("data-values") || "[]");
  } catch (err) {
    return;
  }

  var summary = document.getElementById("gap-chart-summary");
  if (summary) {
    if (!values.length) {
      summary.textContent = "No confirmed gap data in the current filter set.";
    } else {
      summary.textContent =
        "Observed gaps for " +
        values.length +
        " report(s): " +
        values
          .map(function (value, index) {
            return labels[index] + " " + value + " days";
          })
          .join("; ") +
        ".";
    }
  }

  if (!values.length) return;

  var styles = getComputedStyle(document.documentElement);
  var accent = styles.getPropertyValue("--color-accent").trim() || "#1f6f8b";
  var text = styles.getPropertyValue("--color-text").trim() || "#16323b";

  new Chart(canvas, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Gap days",
          data: values,
          backgroundColor: accent,
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
        title: { display: false },
      },
      scales: {
        x: {
          ticks: { color: text },
          grid: { display: false },
        },
        y: {
          beginAtZero: true,
          ticks: { color: text },
          title: { display: true, text: "Calendar days", color: text },
        },
      },
    },
  });
});
