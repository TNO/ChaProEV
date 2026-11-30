import subprocess
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from box import Box
from ETS_CookBook import ETS_CookBook as cook
from matplotlib.figure import Figure


def price_curve(
    battery_proportion: float | np.ndarray,
    reference_price: float,
    stop_trigger: float,
    threshold_trigger: float,
) -> float | np.ndarray:
    return (
        reference_price
        * (stop_trigger - battery_proportion)
        / (battery_proportion - threshold_trigger)
    )


def get_charge_trigger_figure(
    *,
    reference_price: float,
    charge_trigger: float,
    stop_trigger: float,
    y_max: float,
    charge_trigger_settings: Box,
    colors: Box,
) -> Figure:

    charge_trigger_figure, charge_trigger_plot = plt.subplots(
        1,
        1,
        figsize=(
            charge_trigger_settings.figure_width,
            charge_trigger_settings.figure_height,
        ),
    )

    x_max: float = charge_trigger_settings.x_max

    # Colors
    want_charge_color_name: str = charge_trigger_settings.want_charge_color
    want_charge_color: tuple[float, float, float] = cook.get_rgb_from_name(
        want_charge_color_name,
        color_definitions=colors,
    )

    not_want_charge_color_name: str = (
        charge_trigger_settings.not_want_charge_color
    )
    not_want_charge_color: tuple[float, float, float] = cook.get_rgb_from_name(
        not_want_charge_color_name,
        color_definitions=colors,
    )

    line_color_name: str = charge_trigger_settings.dashboard_line_color
    line_color: tuple[float, float, float] = cook.get_rgb_from_name(
        line_color_name,
        color_definitions=colors,
    )
    dashboard_axes_text_color_name: str = (
        charge_trigger_settings.dashboard_axes_text_color
    )
    dashboard_axes_text_color: tuple[float, float, float] = (
        cook.get_rgb_from_name(
            dashboard_axes_text_color_name, color_definitions=colors
        )
    )

    midpoint: float = (stop_trigger + charge_trigger) / 2

    curve_range: np.ndarray = np.linspace(
        start=stop_trigger,
        stop=charge_trigger,
        num=charge_trigger_settings.steps,
        endpoint=False,
    )

    curve_values: np.ndarray = np.asarray(
        price_curve(
            battery_proportion=curve_range,
            reference_price=reference_price,
            stop_trigger=stop_trigger,
            threshold_trigger=charge_trigger,
        ),
        dtype=float,
    )

    # Plot
    charge_trigger_plot.set_xlabel(
        charge_trigger_settings.x_label, color=dashboard_axes_text_color
    )
    x_ticks: list[float] = [0, charge_trigger, midpoint, stop_trigger, 1]
    charge_trigger_plot.set_xticks(x_ticks)
    xtick_labels: list[str] = [
        '0%',
        f'{charge_trigger:.0%} (trigger)',
        f'{midpoint:.0%} (midpoint)',
        f'{stop_trigger:.0%} (stop)',
        '100%',
    ]
    charge_trigger_plot.set_xticklabels(
        xtick_labels, color=dashboard_axes_text_color
    )
    charge_trigger_plot.set_xlim(0, x_max)

    charge_trigger_plot.set_ylabel(
        charge_trigger_settings.y_label_dashboard,
        color=dashboard_axes_text_color,
    )
    y_ticks: list[float] = [0, reference_price, y_max]
    ytick_labels: list[str] = [
        '0.00',
        f'Reference price: {reference_price:.2f}',
        f'{y_max:.2f}',
    ]
    charge_trigger_plot.set_yticks(y_ticks)
    charge_trigger_plot.set_yticklabels(
        ytick_labels, color=dashboard_axes_text_color
    )
    charge_trigger_plot.set_ylim(0, y_max)

    charge_trigger_plot.fill_between(
        x=curve_range,
        y1=0,
        y2=curve_values,
        color=want_charge_color,
        label='Wants to charge',
    )

    charge_trigger_plot.fill_between(
        x=curve_range,
        y1=curve_values,
        y2=y_max,
        color=not_want_charge_color,
        label='Does not want to charge',
    )

    charge_trigger_plot.axvspan(
        0,
        charge_trigger,
        color=want_charge_color,
    )

    charge_trigger_plot.axvspan(
        stop_trigger,
        x_max,
        color=not_want_charge_color,
    )

    charge_trigger_plot.plot(
        curve_range,
        curve_values,
        color=line_color,
    )
    charge_trigger_plot.hlines(
        y=reference_price,
        xmin=0,
        xmax=midpoint,
        colors=line_color,
        linestyles='--',
    )
    charge_trigger_plot.vlines(
        x=midpoint,
        ymin=0,
        ymax=reference_price,
        colors=line_color,
        linestyles='--',
    )

    charge_trigger_plot.vlines(
        x=stop_trigger,
        ymin=0,
        ymax=y_max,
        colors=line_color,
        linestyles=':',
    )

    charge_trigger_plot.vlines(
        x=charge_trigger,
        ymin=0,
        ymax=y_max,
        colors=line_color,
        linestyles=':',
    )

    # Legend and layout
    charge_trigger_plot.legend(loc=charge_trigger_settings.legend_location)
    charge_trigger_plot.set_facecolor('none')
    charge_trigger_figure.patch.set_alpha(0)
    # charge_trigger_figure.tight_layout()

    return charge_trigger_figure


def make_dashboard() -> None:

    explanations_settings_path: Path = Path('explanations.toml')
    explanations_settings: Box = cook.parameters_from_TOML(
        explanations_settings_path
    )

    charge_trigger_settings: Box = explanations_settings.plots.charge_trigger

    st.set_page_config(layout='wide')

    _, plot_box, _ = st.columns([1, 10, 1])
    sliders = st.columns(4)

    with sliders[0]:
        charge_trigger: float = st.slider(
            label='Charge trigger',
            min_value=0.0,
            max_value=100.0,
            value=25.0,
            step=1.0,
            format='%.0f%%',
            key='charge_trigger',
        )
    with sliders[1]:
        stop_trigger: float = st.slider(
            label='Charge trigger',
            min_value=charge_trigger,
            max_value=100.0,
            value=75.0,
            step=1.0,
            format='%.0f%%',
            key='stop_trigger',
        )
    with sliders[2]:
        reference_price: float = st.slider(
            label='Reference price (€/kWh)',
            min_value=0.00,
            max_value=1.00,
            value=0.26,
            step=0.01,
            key='refeence_price',
        )
    with sliders[3]:
        y_max: float = st.slider(
            label='Highest displayed price (€/kWh)',
            min_value=reference_price,
            max_value=max(1.0, 2 * reference_price),
            value=max(0.42, 1.5 * reference_price),
            step=0.01,
            key='y_max',
        )

    charge_trigger_figure: Figure = get_charge_trigger_figure(
        reference_price=reference_price,
        charge_trigger=charge_trigger / 100,
        stop_trigger=stop_trigger / 100,
        y_max=y_max,
        charge_trigger_settings=charge_trigger_settings,
        colors=explanations_settings.colors,
    )

    with plot_box:
        st.pyplot(charge_trigger_figure)
        plt.close(charge_trigger_figure)


def run_dashboard() -> None:
    app_path: Path = Path(__file__).resolve()
    subprocess.run(
        [sys.executable, '-m', 'streamlit', 'run', str(app_path)], check=True
    )


if __name__ == '__main__':

    make_dashboard()
