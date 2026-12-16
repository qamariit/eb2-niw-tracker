document.addEventListener("alpine:init", function () {
  Alpine.data("estimateCalculator", function () {
    return {
      interviewDate: localStorage.getItem("eb2-estimate-interview-date") || "",
      earliest: "",
      latest: "",
      init: function () {
        this.recalculate();
      },
      recalculate: function () {
        var root = this.$el;
        var minGap = parseInt(root.getAttribute("data-min-gap") || "", 10);
        var maxGap = parseInt(root.getAttribute("data-max-gap") || "", 10);
        if (!this.interviewDate || Number.isNaN(minGap) || Number.isNaN(maxGap)) {
          this.earliest = "";
          this.latest = "";
          return;
        }
        localStorage.setItem("eb2-estimate-interview-date", this.interviewDate);
        var base = new Date(this.interviewDate + "T00:00:00");
        var early = new Date(base);
        early.setDate(early.getDate() + minGap);
        var late = new Date(base);
        late.setDate(late.getDate() + maxGap);
        var fmt = function (value) {
          return value.toLocaleDateString("en-GB", {
            day: "numeric",
            month: "short",
            year: "numeric",
          });
        };
        this.earliest = fmt(early);
        this.latest = fmt(late);
      },
    };
  });
});
