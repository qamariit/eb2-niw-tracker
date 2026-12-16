document.addEventListener("DOMContentLoaded", function () {
  var canvas = document.getElementById("board-chart");
  if (!canvas || typeof Chart === "undefined") return;

  var labels = [];
  var values = [];
  try {
    labels = JSON.parse(canvas.getAttribute("data-labels") || "[]");
    values = JSON.parse(canvas.getAttribute("data-values") || "[]");
  } catch (err) {
    return;
  }
  if (!values.length) return;

  var summary = document.getElementById("board-chart-summary");
  if (summary) {
    var peakIndex = values.indexOf(Math.max.apply(null, values));
    summary.textContent =
      "Peak month: " +
      labels[peakIndex] +
      " with " +
      values[peakIndex] +
      " responses. Total across all months: " +
      values.reduce(function (sum, value) {
        return sum + value;
      }, 0) +
      ".";
  }

  new Chart(canvas, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [
        {
          label: "Responses",
          data: values,
          backgroundColor: "#9281c7",
          borderRadius: 8,
        },
      ],
    },
    options: {
      responsive: true,
      plugins: {
        legend: { display: false },
      },
      scales: {
        x: {
          ticks: {
            maxRotation: 60,
            minRotation: 30,
            color: "#6f6290",
            font: { size: 10 },
          },
          grid: { display: false },
        },
        y: {
          beginAtZero: true,
          ticks: { color: "#6f6290" },
          grid: { color: "rgba(146, 129, 199, 0.15)" },
        },
      },
    },
  });
});
