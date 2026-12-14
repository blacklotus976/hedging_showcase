


def transform(X, scaling_method: str, scaler_list: list):
    if scaling_method == 'robust':
        return scaler_list[0].transform(X)
def fit_transform_mf(X, scaling_method: str, scaler_list: list):
    if scaling_method == 'robust':
        return scaler_list[0].fit_transform(X.reshape(1, -1))

def inverse_transform(X, scaling_method: str, scaler_list: list):
    if scaling_method == 'robust':
        return scaler_list[0].inverse_transform(X)
