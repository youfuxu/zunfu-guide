(function () {
  "use strict";

  function track(name) {
    if (typeof window.zunfuTrack === "function") {
      window.zunfuTrack(name);
    }
  }

  document.querySelectorAll("[data-track]").forEach(function (element) {
    element.addEventListener("click", function () {
      track(element.getAttribute("data-track"));
    });
  });

  var form = document.querySelector("[data-inquiry-form]");
  if (!form) return;

  var result = document.getElementById("message-result");
  var messageBox = document.getElementById("generated-message");
  var copyButton = document.getElementById("copy-message");
  var openLine = document.getElementById("open-line");
  var lineUrl = form.getAttribute("data-line-url");
  var productField = form.elements.product;

  function value(name) {
    var field = form.elements[name];
    return field ? String(field.value || "").trim() : "";
  }

  function buildMessage() {
    var lines = [
      "【尊福祭祀商行詢問】",
      "詢問類型：" + value("audience"),
      "使用場合：" + value("occasion"),
      "預計使用日期：" + value("date"),
      "服務地區：" + value("location"),
      "主要品項：" + value("product"),
      "數量或規模：" + value("quantity"),
      "稱呼：" + value("contact")
    ];
    if (value("phone")) lines.push("電話：" + value("phone"));
    if (value("notes")) lines.push("其他需求：" + value("notes"));
    lines.push("（由網站詢問表整理，實際品項、規格、庫存與配送方式請由專人確認。）");
    return lines.join("\n");
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    var message = buildMessage();
    messageBox.value = message;
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "start" });
    track("generate_line_message");
    if (value("audience") !== "family") track("submit_b2b_inquiry");
  });

  if (productField) {
    productField.addEventListener("change", function () {
      if (productField.value) track("view_product");
    });
  }

  copyButton.addEventListener("click", function () {
    var message = messageBox.value;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(message).then(function () {
        copyButton.textContent = "已複製，可開啟 LINE";
        track("copy_line_message");
      });
    } else {
      messageBox.focus();
      messageBox.select();
      document.execCommand("copy");
      copyButton.textContent = "已複製，可開啟 LINE";
      track("copy_line_message");
    }
  });

  if (lineUrl) openLine.href = lineUrl;
}());
