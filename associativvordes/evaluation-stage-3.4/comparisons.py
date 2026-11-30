"""Design-aware statistical routines, with the reference calculations reused."""
import reference as ref


def paired_statistics(groups, *, authorized_design=False):
    if not groups:
        return {'groups': 0, 'mean_delta': None, 'CI': None, 'p_two_sided': None}
    bootstrap = ref.paired_group_bootstrap(groups, design_eligible=authorized_design)
    sign = ref.exact_sign_test(groups.values())
    if not authorized_design:
        sign['p_two_sided'] = None
    return {**bootstrap, **sign}


def survey_statistics(strata, *, authorized_design=False):
    if not authorized_design:
        return {'status': 'no_authorized_sampling_inference', 'point_estimate': None}
    return ref.stratified_ht(strata)


def correct_multiple_tests(p_values):
    return ref.holm({key: value for key, value in p_values.items() if value is not None})
