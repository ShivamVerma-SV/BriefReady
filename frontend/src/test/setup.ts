import '@testing-library/jest-dom/vitest'

// jsdom does not fully implement native <dialog>.showModal() / .close()
if (typeof HTMLDialogElement !== 'undefined') {
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function showModal() {
      this.setAttribute('open', '')
    }
  }
  if (!HTMLDialogElement.prototype.close) {
    HTMLDialogElement.prototype.close = function close() {
      this.removeAttribute('open')
    }
  }
}

Object.assign(navigator, {
  clipboard: {
    writeText: async () => undefined,
  },
})
