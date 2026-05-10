                    mv = ctk.StringVar(value="Pay Now" if i == 0 else "Pending")
                    _pay_mode_vars.append(mv)
                    ctk.CTkOptionMenu(row_f, values=PAY_MODES, variable=mv,
                        width=110, height=32, corner_radius=8,
                        fg_color=("#f1f5f9", NAVY),
                        button_color="#059669" if is_last else ORANGE,
                        button_hover_color="#047857" if is_last else ORANGE_HOV,
                    ).grid(row=0, column=3, padx=(0, 10), pady=8)

            except Exception as e:
                import traceback; traceback.print_exc()
                ctk.CTkLabel(inst_scroll, text=f"Error: {e}", text_color="#ef4444").pack()

        ent_fee.bind("<KeyRelease>", _rebuild_rows)
        ent_disc.bind("<KeyRelease>", _rebuild_rows)
        var_insts.trace_add("write", _rebuild_rows)
        de_adm.bind("<<DateEntrySelected>>", _rebuild_rows)
        modal.after(100, _rebuild_rows)

        def _confirm():
            try:
                fee      = float(ent_fee.get().strip())
                n        = int(var_insts.get())
                adm_date = str(de_adm.get_date())

                try:
                    dv = float(ent_disc.get().strip() or 0)
                except Exception:
                    dv = 0.0
                is_pct        = "Percentage" in var_disc_type.get()
                disc_amt      = round(fee * dv / 100, 2) if is_pct else dv
                disc_amt      = min(disc_amt, fee)
                effective_fee = round(fee - disc_amt, 2)

                if effective_fee < total_paid:
                    messagebox.showerror("Error",
                        "Effective fee (after discount) cannot be less than the booking amount.",
                        parent=modal)
                    return

                if len(_date_entries) != n or len(_amt_entries) != n:
                    messagebox.showerror("Error",
                        "Please enter fee & select installments first.", parent=modal)
                    return

                due_dates = [str(de.get_date()) for de in _date_entries]
                amts = []
                for ae in _amt_entries:
                    try:
                        amts.append(float(ae.get().strip()))
                    except Exception:
                        messagebox.showerror("Error", "Invalid amount in one of the rows.", parent=modal)
                        return

                balance = round(effective_fee - total_paid, 2)
                if abs(sum(amts) - balance) > 1:
                    messagebox.showerror("Error",
                        f"Amounts don't match balance (\u20b9{balance:,.2f}).", parent=modal)
                    return

                self.db.admit_advance_student(iid, fee, n, adm_date, due_dates, amts,
                                              discount=disc_amt)
                messagebox.showinfo("Success",
                    f"{student['name']} has been fully admitted!", parent=modal)
                modal.destroy()
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to admit: {str(e)}", parent=modal)

        ctk.CTkButton(
            frame, text="Confirm Admission", height=42, fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=_confirm
        ).pack(fill="x", pady=(14, 20))
