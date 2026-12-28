import React, { useState } from "react";
import { Modal, Submit } from "./common";
import { api } from "./api";

export default function Profile({ user, refresh, close }) {
  const [status, setStatus] = useState("");
  return (
    <Modal title="Account settings" close={close}>
      <div className="stack">
        <p>{user.email}</p>
        <Submit
          action={async (d) => {
            await api.patch("/me", d);
            setStatus("Name updated");
            refresh();
          }}
        >
          <label>
            Display name
            <input
              name="name"
              defaultValue={user.name}
              required
              minLength={2}
              maxLength={60}
            />
          </label>
          <button>Save name</button>
        </Submit>
        <Submit
          action={async (d, f) => {
            await api.post("/me/password", d);
            f.reset();
            setStatus("Password changed. Other sessions have ended.");
            refresh();
          }}
        >
          <label>
            Current password
            <input
              name="current"
              type="password"
              autoComplete="current-password"
              minLength={10}
              maxLength={128}
              required
            />
          </label>
          <label>
            New password
            <input
              name="password"
              type="password"
              autoComplete="new-password"
              minLength={10}
              maxLength={128}
              required
            />
          </label>
          <button>Change password</button>
        </Submit>
        {status && <strong role="status">{status}</strong>}
        <Submit
          action={async () => {
            await api.post("/me/sign-out-all");
            close();
            refresh();
          }}
        >
          <button className="soft">Sign out on all devices</button>
        </Submit>
      </div>
    </Modal>
  );
}
