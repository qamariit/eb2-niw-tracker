document.addEventListener("alpine:init", function () {
  Alpine.data("prepChecklist", function (total) {
    return {
      total: total,
      state: {},
      init: function () {
        try {
          this.state = JSON.parse(localStorage.getItem("eb2-prep-checklist") || "{}");
        } catch (err) {
          this.state = {};
        }
      },
      get done() {
        return Object.keys(this.state).filter(function (key) {
          return this.state[key];
        }, this).length;
      },
      get percent() {
        if (!this.total) return 0;
        return Math.round((this.done / this.total) * 100);
      },
      toggle: function (id) {
        this.state[id] = !this.state[id];
        localStorage.setItem("eb2-prep-checklist", JSON.stringify(this.state));
      },
    };
  });
});
