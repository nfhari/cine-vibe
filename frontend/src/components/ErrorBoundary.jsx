import { Component } from 'react'

export default class ErrorBoundary extends Component {
  state = { error: null }

  static getDerivedStateFromError(error) {
    return { error }
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <div className="page">
        <div className="error-box" role="alert">
          <strong>Something broke on this screen.</strong>
          <p className="muted">{String(this.state.error.message || this.state.error)}</p>
          <button className="btn btn-ghost small" onClick={() => (window.location.href = '/')}>
            Back to home
          </button>
        </div>
      </div>
    )
  }
}
