import time
import numpy as np
import torch
from pytorch_lightning import Trainer
from torch.utils.data import DataLoader
# from Futures_Statistics.NN.Xristoforia_collections.MODELS_FROM_MY_GRANDPAS_BASEMENT.ImplementedModels.RKWixer.Core.RKWixerTSMixerWrappers import LightningModuleWrapper
from Futures_Statistics.Wrappers import *

#TODO: PASS HERE ALL THE HEAVY TRAINING IN THE RKWixerAPI
def try_training_with_all_data_loaded_on_vram(model,
                                              dataset,
                                              dataloader_args,
                                              special_activation_class=None,
                                              epochs=500,
                                              precision=16,
                                              pl_trainer_kwargs=None,
                                              custom_train_loss=None,
                                              accelerator='gpu',
                                              callbacks=[],
                                              accumulate_grad_batches=1,
                                              total_len=None):

    start_time = time.time()

    total_samples = len(dataset) if total_len is None else total_len
    print(f'Total samples in dataset: {total_samples}')
    steps_per_epoch = int(np.ceil(total_samples / model.batch_size))
    if custom_train_loss is not None:
        custom_train_loss.set_steps_per_epoch(steps_per_epoch)
        print(f'Steps per epoch set to {steps_per_epoch} for custom train loss.')
        custom_train_loss.reset_call_count()

    trainer_kwargs = pl_trainer_kwargs.copy()
    trainer_kwargs['precision'] = precision
    trainer_kwargs['max_epochs'] = 5
    if callbacks is not None and len(callbacks) > 0:
        trainer_kwargs['callbacks'] = callbacks
    if type(precision) != str:
        precision = str(precision)

    if '32' in precision or '64' in precision:
        print(f'With precision set to {precision}, we are gonna use normal darts functions')
        trainer_kwargs = pl_trainer_kwargs.copy()
        trainer_kwargs['max_epochs'] = epochs
        pl_trainer = Trainer(**trainer_kwargs)
        print(f'Main train loop for {epochs} epochs')
        model.fit_from_dataset(
            train_dataset=dataset,
            val_dataset=None,
            trainer=pl_trainer,
            epochs=epochs,
            verbose=True,
            dataloader_kwargs=dataloader_args,
        )
        end_time = time.time()

        #TODO: To be accessed with model instance?
        if special_activation_class is not None:
            if hasattr(special_activation_class, 'get_weights'):
                print(f"Weights after training: {special_activation_class.get_weights()}")
        print(f'Finished training on all data in {end_time - start_time:.2f} seconds.')

    elif '16' in precision:
        print(f'Darts functions don\'t support 16-bit precision, so we are gonna use custom training loop with autocast')
        start_time = time.time()
        print(f"Mini train loop for initializing everything")
        print(trainer_kwargs)
        pl_trainer = Trainer(
                         accelerator=accelerator,
                         devices=1,
                         precision=precision,
                         enable_progress_bar=True,
                         log_every_n_steps=50,
                         detect_anomaly=False,)
                         # **trainer_kwargs)

        model.fit_from_dataset(
            train_dataset=dataset,
            val_dataset=None,
            trainer=pl_trainer,
            epochs=5,
            verbose=True,
            dataloader_kwargs=dataloader_args,
        )

        #TODO: remove later after confirmations
        print(model.use_reversible_instance_norm)
        print(hasattr(model, 'revin'))
        if hasattr(model, 'revin'):
            print(model.revin)

        try:
            model.model.train_criterion.reset_call_count()
            model.model.train_criterion.set_steps_per_epoch(steps_per_epoch)
        except Exception as e:
            print(f'Train loss does\'nt  seem to be bound on epochs, or the method is missing:\n\t{e}')
            pass

        model1 =model.model
        model1 = LightningModuleWrapper(model1)
        #TODO: compile later
        # torch.compile(model1)
        print(f'Main train loop for {epochs} epochs')
        pl_trainer = Trainer(accumulate_grad_batches=accumulate_grad_batches,
                             accelerator=accelerator,
                             devices=1,
                             precision=precision,
                             max_epochs=epochs,
                             enable_progress_bar=True,
                             log_every_n_steps=50,
                             callbacks=callbacks if callbacks is not None and len(callbacks) > 0 else [],)
                             # **trainer_kwargs)

        dataloader = DataLoader(dataset, **dataloader_args)
        pl_trainer.fit(model1, dataloader)
        end_time = time.time()
        # TODO: To be accessed with model instance?
        if special_activation_class is not None:
            if hasattr(special_activation_class, 'get_weights'):
                print(f"Weights after training: {special_activation_class.get_weights()}")
        print(f'Finished training on all data in {end_time - start_time:.2f} seconds.')
        model.model = model1

    return model










