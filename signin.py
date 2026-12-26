# SPDX-License-Identifier: MIT
"""Standalone GTK account window. No credentials cross the shell plugin IPC."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

from account import Account, SetupError, validate

try:
    import gi
    gi.require_version('Gtk', '4.0')
    from gi.repository import GLib, Gtk
except (ImportError, ValueError):
    sys.exit(2)

ROOT = Path(__file__).resolve().parent
CSS = b"""
.proton { padding: 26px 32px 30px; }
.brand { font-weight: 700; font-size: 15px; }
.heading { font-weight: 750; font-size: 23px; }
.field { font-weight: 600; margin-top: 5px; }
.input { min-height: 38px; border-radius: 9px; padding: 0 10px; }
.connect { background: #6545d9; color: white; border-radius: 10px;
           min-height: 39px; font-weight: bold; margin-top: 6px; }
.connect:hover { background: #7456e5; }
.connect:disabled { opacity: 0.65; }
.note { opacity: .82; font-size: 13px; }
"""


def label(text, style=''):
    item = Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=42)
    if style:
        item.add_css_class(style)
    return item


def button(text, callback, style='flat'):
    item = Gtk.Button(label=text)
    item.add_css_class(style)
    item.connect('clicked', callback)
    return item


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='ProtonSync', default_width=430, resizable=False)
        self.saved = False
        self.busy = False
        self.connect('close-request', lambda *_: self.busy)
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(self.get_display(), provider, 600)
        header = Gtk.HeaderBar()
        row = Gtk.Box(spacing=9)
        row.append(Gtk.Image.new_from_file(str(ROOT / 'assets/icon.svg')))
        row.get_first_child().set_pixel_size(26)
        row.append(label('ProtonSync', 'brand'))
        header.set_title_widget(row)
        self.set_titlebar(header)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.box.add_css_class('proton')
        self.set_child(self.box)
        if not shutil.which('rclone'):
            self.box.append(label('Install rclone to sign in', 'heading'))
            self.box.append(label('Run this command in a terminal, then reopen ProtonSync.'))
            cmd = label('omarchy pkg add rclone', 'monospace')
            cmd.set_selectable(True)
            self.box.append(cmd)
            return
        try:
            self.account = Account()
        except (OSError, ValueError, SetupError, subprocess.SubprocessError) as exc:
            self.box.append(label('Check your account settings', 'heading'))
            self.box.append(label(str(exc) if isinstance(exc, SetupError) else 'Check your ProtonSync and rclone settings.'))
            self.box.append(button('Open rclone', self.advanced, 'connect'))
            return
        self.form()

    def field(self, parent, title, secret=False):
        widget = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
        widget.add_css_class('input')
        caption = label(title, 'field')
        caption.set_mnemonic_widget(widget)
        parent.append(caption)
        parent.append(widget)
        return widget

    def form(self):
        returning = bool(self.account.username)
        self.box.append(label('Reconnect Proton Drive' if returning else 'Sign in to Proton Drive', 'heading'))
        self.fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        self.box.append(self.fields)
        self.user = self.field(self.fields, 'Email or username')
        self.user.set_text(self.account.username)
        self.user.set_editable(not returning)
        self.user.set_input_purpose(Gtk.InputPurpose.EMAIL)
        self.password = self.field(self.fields, 'Password', True)
        extra = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        if self.account.automatic_2fa:
            self.fields.append(label('Two-factor codes are filled in automatically.', 'note'))
            self.code = self.field(extra, 'Use a code for this sign-in only')
        else:
            self.code = self.field(self.fields, 'Two-factor code (optional)')
        self.code.set_placeholder_text('6 digits')
        self.code.set_input_purpose(Gtk.InputPurpose.DIGITS)
        self.user.connect('activate', lambda *_: self.password.grab_focus())
        for field in (self.password, self.code):
            field.connect('activate', self.submit)
        self.more = Gtk.Expander(label='More options')
        mailbox_title = 'Update mailbox password' if self.account.two_passwords else 'Separate mailbox password'
        self.mailbox = self.field(extra, mailbox_title, True)
        if self.account.two_passwords:
            self.mailbox.set_placeholder_text('Keep current password')
        self.mailbox.connect('activate', self.submit)
        extra.append(button('Manage accounts in rclone…', self.advanced))
        self.more.set_child(extra)
        self.fields.append(self.more)
        self.error = label('', 'error')
        self.error.set_visible(False)
        self.box.append(self.error)
        self.action = 'Reconnect' if returning else 'Sign in'
        self.primary = button(self.action, self.submit, 'connect')
        self.box.append(self.primary)
        self.box.append(label('rclone saves your login on this device.', 'note'))
        if not returning:
            self.box.append(button('First time? Open Proton Drive online', lambda *_:
                                   subprocess.Popen(['xdg-open', 'https://drive.proton.me'])))
        (self.password if returning else self.user).grab_focus()

    def advanced(self, *_):
        subprocess.Popen(['omarchy', 'launch', 'terminal', 'python3', str(ROOT / 'auth.py'), '--login'])
        self.close()

    def submit(self, *_):
        if self.busy:
            return
        values = (self.user.get_text().strip(), self.password.get_text(),
                  self.code.get_text().replace(' ', '') if not self.account.automatic_2fa or self.more.get_expanded() else '',
                  self.mailbox.get_text() if self.more.get_expanded() else '')
        try:
            validate(*values)
        except SetupError as exc:
            self.error.set_text(str(exc))
            self.error.set_visible(True)
            (self.user if not values[0] else self.password if not values[1] else self.code).grab_focus()
            return
        self.error.set_visible(False)
        self.set_focus(None)
        self.busy = True
        self.fields.set_sensitive(False)
        self.primary.set_sensitive(False)
        self.primary.set_label('Connecting…')
        threading.Thread(target=self.connect_account, args=values, daemon=True).start()

    def connect_account(self, *values):
        try:
            self.account.connect(*values)
        except SetupError as exc:
            GLib.idle_add(self.finish, str(exc))
        except Exception:
            GLib.idle_add(self.finish, 'Could not save your login. Check your rclone settings and try again.')
        else:
            GLib.idle_add(self.finish, '')

    def finish(self, message):
        self.busy = False
        self.code.set_text('')
        if message:
            self.fields.set_sensitive(True)
            self.primary.set_sensitive(True)
            self.primary.set_label('Try again')
            self.error.set_text(message)
            self.error.set_visible(True)
            if 'code' in message and 'password' not in message:
                if self.account.automatic_2fa:
                    self.more.set_expanded(True)
                self.code.grab_focus()
            else:
                self.password.grab_focus()
            return
        self.saved = True
        self.password.set_text('')
        self.mailbox.set_text('')
        while self.box.get_first_child():
            self.box.remove(self.box.get_first_child())
        icon = Gtk.Image.new_from_file(str(ROOT / 'assets/bar-synced.svg'))
        icon.set_pixel_size(54)
        icon.set_halign(Gtk.Align.START)
        self.box.append(icon)
        self.box.append(label('Proton Drive connected', 'heading'))
        if not (self.account.state / 'initialized').exists():
            self.box.append(label('Choose your folders before starting your first sync.'))
            self.box.append(button('Open sync setup', self.guide, 'connect'))
        else:
            self.box.append(label('Your existing sync settings are unchanged.'))
        self.box.append(button('Done', lambda *_: self.close()))

    def guide(self, *_):
        subprocess.Popen(['xdg-open', str(ROOT / 'docs/SETUP.md')])
        self.close()


if __name__ == '__main__':
    os.umask(0o077)
    app = Gtk.Application(application_id='io.github.BenLewies.ProtonSync')
    def activate(application):
        if not application.get_active_window():
            application.dialog = Window(application)
        application.dialog.present()
    app.connect('activate', activate)
    code = app.run([])
    sys.exit(code or (0 if getattr(getattr(app, 'dialog', None), 'saved', False) else 3))
