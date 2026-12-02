/*
 * "← Back" button: goes one step back, like the browser's back button.
 *
 * If there is no previous page inside our app (the user opened the link
 * directly, e.g. in a new tab), going back would leave the app, so we
 * go to `fallback` instead.
 *
 * React Router stores the position in the history as `window.history.state.idx`
 * (0 = the first page opened in this tab).
 */
import { useNavigate } from "react-router-dom";
import Icon from "./Icon";

export default function BackButton({ fallback = "/" }) {
  const navigate = useNavigate();

  function goBack() {
    const hasPreviousPage = (window.history.state?.idx ?? 0) > 0;
    if (hasPreviousPage) navigate(-1);
    else navigate(fallback);
  }

  return (
    <button type="button" className="back-btn" onClick={goBack}>
      <Icon name="arrowLeft" />
      Back
    </button>
  );
}
